"""Durable task claiming and pinned worker-job construction."""

import copy
import hashlib
import json
import os
import re
import sqlite3
import time
import urllib.parse

import yaml
from jsonschema import Draft202012Validator

MAX_TOTAL_ATTEMPTS = 8
TASK_DB_PATH = os.environ.get("TASK_DB_PATH", "/data/tasks/tasks.sqlite3")
TASK_ID = re.compile(r"[0-9a-f]{32}")


def validate_task_id(task_id):
    if not isinstance(task_id, str) or not TASK_ID.fullmatch(task_id):
        raise ValueError("invalid-task-id")
    return task_id


def task_database(path: str | None = None):
    path = path or TASK_DB_PATH
    db = sqlite3.connect(path, timeout=30, isolation_level=None)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA journal_mode=DELETE")
    db.execute("PRAGMA synchronous=FULL")
    db.execute("PRAGMA busy_timeout=30000")
    db.execute("""CREATE TABLE IF NOT EXISTS tasks (
        task_id TEXT PRIMARY KEY, repo TEXT, issue INTEGER, status TEXT NOT NULL,
        payload TEXT NOT NULL, result TEXT, job TEXT, lifecycle TEXT NOT NULL DEFAULT 'pending',
        sync_started REAL NOT NULL DEFAULT 0, credential_ref TEXT, callback_hash TEXT,
        retry_of TEXT, retry_key TEXT, credential_cleanup TEXT NOT NULL DEFAULT 'retained',
        attempts INTEGER NOT NULL DEFAULT 0, claim_owner TEXT, claimed_at REAL,
            config_version TEXT, config_hash TEXT, plan TEXT, retry_feedback TEXT,
            role TEXT NOT NULL DEFAULT 'coder', pr_url TEXT, judge_review TEXT,
            worker_endpoint_index INTEGER)""")
    columns = {row[1] for row in db.execute("PRAGMA table_info(tasks)")}
    for name, declaration in (("attempts", "INTEGER NOT NULL DEFAULT 0"), ("claim_owner", "TEXT"),
                              ("claimed_at", "REAL"), ("config_version", "TEXT"),
                              ("config_hash", "TEXT"), ("plan", "TEXT"), ("retry_feedback", "TEXT"),
                              ("worker_endpoint_index", "INTEGER"), ("role", "TEXT NOT NULL DEFAULT 'coder'"),
                              ("pr_url", "TEXT"), ("judge_review", "TEXT")):
        if name not in columns:
            db.execute(f"ALTER TABLE tasks ADD COLUMN {name} {declaration}")
    db.execute("""CREATE TABLE IF NOT EXISTS worker_endpoint_state (
        singleton INTEGER PRIMARY KEY CHECK(singleton = 1), next_index INTEGER NOT NULL)""")
    db.execute("INSERT OR IGNORE INTO worker_endpoint_state(singleton,next_index) VALUES(1,0)")
    db.execute("""CREATE TABLE IF NOT EXISTS task_events (
        event_id INTEGER PRIMARY KEY AUTOINCREMENT, task_id TEXT NOT NULL, created_at REAL NOT NULL,
        attempt INTEGER NOT NULL, actor TEXT NOT NULL, action TEXT NOT NULL, outcome TEXT NOT NULL,
        reason TEXT, validation_status TEXT, score REAL, review_topics TEXT NOT NULL DEFAULT '[]',
        failure_details TEXT)""")
    db.execute("""CREATE TABLE IF NOT EXISTS agent_config_versions (
        config_hash TEXT PRIMARY KEY, config_version TEXT NOT NULL UNIQUE, revision INTEGER NOT NULL UNIQUE,
        catalog TEXT NOT NULL, catalog_schema TEXT NOT NULL, runtime_config TEXT NOT NULL,
        created_at REAL NOT NULL, created_by TEXT NOT NULL)""")
    db.execute("""CREATE TABLE IF NOT EXISTS agent_config_state (
        singleton INTEGER PRIMARY KEY CHECK(singleton = 1), active_config_hash TEXT NOT NULL)""")
    event_columns = {row[1] for row in db.execute("PRAGMA table_info(task_events)")}
    if "failure_details" not in event_columns:
        db.execute("ALTER TABLE task_events ADD COLUMN failure_details TEXT")
    db.execute("CREATE INDEX IF NOT EXISTS task_events_by_task ON task_events(task_id, event_id)")
    return db


EVENT_REASONS = {
    "no-op-edit", "empty-or-invalid-edits", "invalid-generation-output", "invalid-generated-edit",
    "edit-outside-policy", "unsafe-edit-path", "protected-edit-path", "secret-in-model-context",
    "edits-not-applied", "empty-patch", "validation-failed", "validation-output-too-large",
    "coder-http-error", "worker-result-timeout", "worker-candidate-failed", "candidate-patch-edits-mismatch",
    "candidate-edit-set-mismatch", "candidate-validation-not-passed", "task-execution-failed",
    "max-total-attempts-exhausted", "planner-credential-required", "planner-output-invalid",
    "judge-credential-required", "judge-score-invalid", "task-authentication-unsupported",
    "task-catalog-hash-mismatch", "task-catalog-schema-invalid", "task-catalog-version-unsupported",
    "task-catalog-role-set-invalid", "task-catalog-role-invalid", "task-catalog-capability-boundary-invalid",
    "pr-policy-required", "pr-base-branch-not-allowed", "pr-reviewer-policy-invalid",
    "pr-publication-credential-required", "candidate-publish-data-missing", "base-branch-changed",
    "existing-task-branch-conflict", "existing-pr-policy-conflict", "pr-creation-unverified", "pr-identity-invalid",
    "judge-rejected", "checkpoint-store-unavailable",
}
EVENT_TOPICS = ("tests", "correctness", "security", "scope", "patch-integrity")


def record_task_event(db, task_id, attempt, actor, action, outcome, *, reason=None, validation_status=None,
                      score=None, review_topics=(), failure_details=None, claim_owner=None,
                      claim_attempt=None, task_updates=None):
    if actor not in ("supervisor", "worker", "judge") or action not in (
            "claim", "plan", "dispatch", "candidate", "review", "publish", "task") or outcome not in (
            "started", "recorded", "reused", "dispatched", "returned", "failed", "accepted", "rejected", "retrying", "completed"):
        raise ValueError("invalid-operational-event")
    safe_reason = reason if reason in EVENT_REASONS else None
    safe_validation = validation_status if validation_status in ("passed", "failed", "not-run") else None
    safe_score = score if type(score) in (int, float) and 0 <= score <= 1 else None
    topics = [topic for topic in EVENT_TOPICS if topic in review_topics]
    details = safe_failure_details(failure_details, actor, action, outcome, safe_reason)
    task_updates = task_updates or {}
    if set(task_updates) - {"pr_url", "judge_review"}:
        raise ValueError("invalid-task-event-update")
    db.execute("BEGIN IMMEDIATE")
    try:
        if claim_owner is not None:
            task = db.execute("SELECT status,claim_owner,attempts FROM tasks WHERE task_id=?", (task_id,)).fetchone()
            if (task is None or task["status"] != "running" or task["claim_owner"] != claim_owner
                    or (claim_attempt is not None and task["attempts"] != claim_attempt)):
                raise RuntimeError("task-claim-lost")
            for name, value in task_updates.items():
                if name == "pr_url":
                    updated = db.execute("""UPDATE tasks SET pr_url=? WHERE task_id=? AND status='running'
                        AND claim_owner=? AND attempts=? AND (pr_url IS NULL OR pr_url=?)""",
                                         (value, task_id, claim_owner, task["attempts"], value))
                else:
                    updated = db.execute("""UPDATE tasks SET judge_review=? WHERE task_id=? AND status='running'
                        AND claim_owner=? AND attempts=?""", (value, task_id, claim_owner, task["attempts"]))
                if updated.rowcount != 1:
                    raise RuntimeError("task-claim-lost")
        db.execute("""INSERT INTO task_events(task_id,created_at,attempt,actor,action,outcome,reason,
            validation_status,score,review_topics,failure_details) VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
            (task_id, time.time(), max(1, min(8, int(attempt))), actor, action, outcome, safe_reason,
             safe_validation, safe_score, json.dumps(topics), json.dumps(details) if details else None))
        db.execute("""DELETE FROM task_events WHERE task_id=? AND event_id NOT IN
            (SELECT event_id FROM task_events WHERE task_id=? ORDER BY event_id DESC LIMIT 128)""", (task_id, task_id))
        db.commit()
    except Exception:
        db.rollback()
        raise


def safe_failure_details(details, actor, action, outcome, reason):
    if (actor != "judge" or action != "review" or outcome != "rejected" or reason != "judge-rejected"
            or not isinstance(details, dict) or details.get("stage") != "judge"
            or details.get("code") != "review-rejected"):
        return None
    summary = details.get("summary")
    if (not isinstance(summary, str) or not 1 <= len(summary) <= 500
            or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 ,.;:!?()'-]*", summary)
            or re.search(r"https?://|bearer|api[-_ ]?key|token|password|secret|credential|private",
                         summary, re.IGNORECASE)
            or re.search(r"[A-Z0-9]{32,}", summary)):
        return None
    return {"stage": "judge", "code": "review-rejected", "summary": summary}


def safe_judge_review(review, source_texts=()):
    """Keep a concise rationale only when it is plain language, not an excerpt."""
    if not isinstance(review, str):
        return None
    text = " ".join(review.split())
    if not text or len(text) > 4000:
        return None
    if (not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 ,.;:!?()'-]*", text)
            or re.search(r"https?://|bearer|api[-_ ]?key|token|password|secret|credential|private",
                         text, re.IGNORECASE)
            or re.search(r"[A-Z0-9]{32,}", text)):
        return None
    words = re.findall(r"[A-Za-z0-9_]{3,}", text.lower())
    review_phrases = {tuple(words[index:index + 4]) for index in range(max(0, len(words) - 3))}
    for source in source_texts:
        source_words = re.findall(r"[A-Za-z0-9_]{3,}", str(source).lower())
        source_phrases = {tuple(source_words[index:index + 4]) for index in range(max(0, len(source_words) - 3))}
        if review_phrases & source_phrases:
            return None
    return text[:500]


def review_topics(review):
    text = str(review)[:4000].lower()
    return [topic for topic, pattern in (
        ("tests", r"\b(test\w*|coverage|validation)\b"),
        ("correctness", r"\b(bug\w*|correct\w*|logic|behavior|requirement\w*)\b"),
        ("security", r"\b(secur\w*|secret\w*|credential\w*|unsafe)\b"),
        ("scope", r"\b(scope|unrelated|unnecessary)\b"),
        ("patch-integrity", r"\b(patch|diff|unchanged|no-op)\b"),
    ) if re.search(pattern, text)]


def _safe_noop_paths(edit_rejections):
    if not isinstance(edit_rejections, list) or not 1 <= len(edit_rejections) <= 8:
        return []
    paths, indexes = [], set()
    for rejection in edit_rejections:
        if not isinstance(rejection, dict):
            return []
        index, path = rejection.get("edit_index"), rejection.get("path")
        if (rejection.get("stage") != "worker-edit-filter" or rejection.get("reason") != "no-op-edit"
                or type(index) is not int or not 0 <= index < 8 or index in indexes
                or not isinstance(path, str) or not 1 <= len(path) <= 128 or not path.isascii()
                or not path.isprintable() or path.startswith("/") or "\\" in path
                or any(part in ("", ".", "..") for part in path.split("/"))):
            return []
        indexes.add(index)
        paths.append(path)
    return paths


def failure_feedback(stage, reason, attempt, review="", edit_rejections=None):
    """Keep only closed-vocabulary diagnostics, never raw exceptions or model text."""
    allowed_reasons = {
        "no-op-edit", "empty-or-invalid-edits", "invalid-generation-output",
        "invalid-generated-edit", "edit-outside-policy", "unsafe-edit-path",
        "protected-edit-path", "secret-in-model-context", "edits-not-applied",
        "empty-patch", "validation-failed", "validation-output-too-large",
        "coder-http-error", "worker-result-timeout", "worker-candidate-failed",
        "candidate-patch-edits-mismatch", "candidate-edit-set-mismatch",
        "candidate-validation-not-passed", "task-execution-failed",
    }
    code = str(reason).split(":", 1)[0]
    feedback = {"stage": stage, "attempt": min(MAX_TOTAL_ATTEMPTS, max(1, int(attempt))),
                "reason": code if code in allowed_reasons else "task-execution-failed"}
    if stage == "worker" and feedback["reason"] == "no-op-edit":
        rejected_paths = _safe_noop_paths(edit_rejections)
        if rejected_paths:
            feedback["rejected_paths"] = rejected_paths
    if stage == "judge":
        feedback["reason"] = "judge-rejected"
        # Extract topics, not excerpts: redaction alone cannot safely remove arbitrary
        # source, prompts, credentials, or instructions from a free-form review.
        feedback["review_topics"] = review_topics(review)
    return json.dumps(feedback, sort_keys=True)


def requeue_failed_task(db, task_id, owner, feedback):
    # A worker Job belongs to the failed attempt, not the next queued attempt.
    db.execute("""UPDATE tasks SET status='queued', result=NULL, job=NULL, retry_feedback=?,
        claim_owner=NULL, claimed_at=NULL WHERE task_id=? AND claim_owner=?""",
        (feedback, task_id, owner))


def claim_queued_task(db, owner: str, now: float | None = None, lease_seconds: int = 900,
                      max_attempts: int = MAX_TOTAL_ATTEMPTS, max_active_tasks: int = 2):
    if type(max_active_tasks) is not int or not 1 <= max_active_tasks <= 2:
        raise ValueError("worker-parallelism-invalid")
    now = time.time() if now is None else now
    db.execute("BEGIN IMMEDIATE")
    row = db.execute("""SELECT * FROM tasks WHERE status='queued'
        OR (status='running' AND (claimed_at IS NULL OR claimed_at < ?))
        ORDER BY CASE WHEN status='running' THEN 0 ELSE 1 END, rowid LIMIT 1""",
                     (now - lease_seconds,)).fetchone()
    if row is None:
        db.commit()
        return None
    active = db.execute("SELECT COUNT(*) FROM tasks WHERE status='running'").fetchone()[0]
    if active - int(row["status"] == "running") >= max_active_tasks:
        db.commit()
        return None
    attempts = row["attempts"] or 0
    if attempts >= max_attempts and row["status"] == "queued":
        db.execute("UPDATE tasks SET status='running', claim_owner=?, claimed_at=? WHERE task_id=?",
                   (owner, now, row["task_id"]))
        claimed = db.execute("SELECT * FROM tasks WHERE task_id=?", (row["task_id"],)).fetchone()
        db.commit()
        return claimed
    next_attempt = attempts + (1 if row["status"] == "queued" else 0)
    db.execute("UPDATE tasks SET status='running', attempts=?, claim_owner=?, claimed_at=? WHERE task_id=?",
               (next_attempt, owner, now, row["task_id"]))
    if row["status"] == "queued":
        db.execute("UPDATE tasks SET worker_endpoint_index=NULL WHERE task_id=?", (row["task_id"],))
    claimed = db.execute("SELECT * FROM tasks WHERE task_id=?", (row["task_id"],)).fetchone()
    db.commit()
    return claimed


def allocate_worker_endpoint(db, task_id: str, owner: str, endpoint_count: int):
    if type(endpoint_count) is not int or not 1 <= endpoint_count <= 2:
        raise ValueError("worker-endpoint-pool-invalid")
    db.execute("BEGIN IMMEDIATE")
    try:
        task = db.execute("SELECT claim_owner,worker_endpoint_index FROM tasks WHERE task_id=?",
                          (task_id,)).fetchone()
        if task is None or task["claim_owner"] != owner:
            raise RuntimeError("task-claim-lost")
        if task["worker_endpoint_index"] is None:
            next_index = db.execute("SELECT next_index FROM worker_endpoint_state WHERE singleton=1").fetchone()[0]
            db.execute("UPDATE worker_endpoint_state SET next_index=? WHERE singleton=1", (next_index + 1,))
            db.execute("UPDATE tasks SET worker_endpoint_index=? WHERE task_id=? AND claim_owner=?",
                       (next_index, task_id, owner))
        else:
            next_index = task["worker_endpoint_index"]
        db.commit()
        return next_index % endpoint_count
    except Exception:
        db.rollback()
        raise


def release_task_claim(db, task_id: str, owner: str, requeue: bool = True):
    status = "queued" if requeue else "running"
    db.execute("UPDATE tasks SET status=?, claim_owner=NULL, claimed_at=NULL WHERE task_id=? AND claim_owner=?",
               (status, task_id, owner))


def load_pinned_catalog(task, k8s_request, db=None):
    pinned = db.execute("SELECT * FROM agent_config_versions WHERE config_hash=?", (task["config_hash"],)).fetchone() if db else None
    if pinned:
        content = pinned["catalog"]
        schema_content = pinned["catalog_schema"]
        runtime_content = pinned["runtime_config"]
    else:
        namespace = os.environ.get("POD_NAMESPACE", "orchestrator")
        prefix = os.environ.get("AGENT_CATALOG_NAME_PREFIX", "orchestrator-agent-catalog-")
        name = prefix + (task["config_hash"] or "")[:12]
        config = k8s_request("GET", f"/api/v1/namespaces/{namespace}/configmaps/{name}")
        content = config.get("data", {}).get("agent-roles.yaml", "")
        schema_content = config.get("data", {}).get("agent-roles.schema.json", "")
        runtime_content = config.get("data", {}).get("runtime-config.json", "")
    if (not content or not schema_content
                or not runtime_content
                or hashlib.sha256((content + schema_content + runtime_content).encode()).hexdigest() != task["config_hash"]):
        raise RuntimeError("task-catalog-hash-mismatch")
    catalog = yaml.safe_load(content)
    schema = json.loads(schema_content)
    validator = Draft202012Validator(schema)
    if any(validator.iter_errors(catalog)):
        raise RuntimeError("task-catalog-schema-invalid")
    if not isinstance(catalog, dict) or catalog.get("spec_version") != 1 or catalog.get("config_version") != task["config_version"]:
        raise RuntimeError("task-catalog-version-unsupported")
    roles = catalog.get("roles")
    if not isinstance(roles, dict) or set(roles) != {"coder", "doc", "judge"}:
        raise RuntimeError("task-catalog-role-set-invalid")
    allowed_tools = {"repository_read", "candidate_edit", "sandbox_validation", "candidate_review"}
    for role_id, role in roles.items():
        if (not isinstance(role, dict) or role.get("id") != role_id
                or role.get("endpoint_alias") != ("judge" if role_id == "judge" else "coder")
                or not set(role.get("tools", [])) <= allowed_tools):
            raise RuntimeError("task-catalog-role-invalid")
    worker_tools = {"repository_read", "candidate_edit", "sandbox_validation"}
    if (set(roles["coder"].get("tools", [])) != worker_tools
            or set(roles["doc"].get("tools", [])) != worker_tools
            or set(roles["judge"].get("tools", [])) != {"candidate_review"}):
        raise RuntimeError("task-catalog-capability-boundary-invalid")
    runtime = json.loads(runtime_content)
    required = {"acceptor_url", "coder_url", "coder_model", "coder_native_download", "judge_url", "judge_model",
                "threshold", "max_total_attempts", "allowed_base_branches", "reviewers",
                "repo_policies", "worker_parallelism", "worker_inference_endpoints"}
    if (not isinstance(runtime, dict) or not required <= runtime.keys()
            or runtime.get("version") != task["config_version"] or runtime.get("catalog") != content
            or runtime.get("max_total_attempts") != MAX_TOTAL_ATTEMPTS
            or type(runtime.get("threshold")) not in (float, int)
            or not 0 <= runtime["threshold"] <= 1
            or type(runtime.get("worker_parallelism")) is not int
            or not 1 <= runtime["worker_parallelism"] <= 2):
        raise RuntimeError("task-runtime-config-invalid")
    worker_endpoints = runtime["worker_inference_endpoints"]
    if not isinstance(worker_endpoints, list) or len(worker_endpoints) not in (1, 2):
        raise RuntimeError("task-runtime-config-invalid")
    endpoint_urls = []
    for endpoint in worker_endpoints:
        if (not isinstance(endpoint, dict) or set(endpoint) != {"url", "model"}
                or not isinstance(endpoint.get("url"), str)
                or endpoint.get("model") != runtime["coder_model"]):
            raise RuntimeError("task-runtime-config-invalid")
        endpoint_url = endpoint["url"]
        parsed = urllib.parse.urlsplit(endpoint_url)
        if (parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.username or parsed.password
                or parsed.path != "/v1" or parsed.query or parsed.fragment
                or endpoint_url == runtime["judge_url"] or endpoint_url in endpoint_urls):
            raise RuntimeError("task-runtime-config-invalid")
        endpoint_urls.append(endpoint_url)
    if runtime["coder_url"] not in endpoint_urls:
        raise RuntimeError("task-runtime-config-invalid")
    review_margin = runtime.get("judge_review_margin", 0.1)
    if type(review_margin) not in (float, int) or not 0 <= review_margin <= 1:
        raise RuntimeError("task-runtime-config-invalid")
    runtime["judge_review_margin"] = review_margin
    prompts = runtime.get("prompts", {"worker": "", "planner": "", "judge": ""})
    if (not isinstance(prompts, dict) or set(prompts) != {"worker", "planner", "judge"}
            or any(not isinstance(value, str) or len(value) > 2000 for value in prompts.values())):
        raise RuntimeError("task-runtime-config-invalid")
    runtime["prompts"] = prompts
    for endpoint in (runtime["acceptor_url"], runtime["coder_url"], runtime["judge_url"]):
        parsed = urllib.parse.urlsplit(endpoint)
        if parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
            raise RuntimeError("task-runtime-endpoint-invalid")
    return catalog, runtime


def dispatch_task(task, runtime, k8s_request):
    namespace = os.environ.get("POD_NAMESPACE", "orchestrator")
    template_name = os.environ.get("WORKER_JOB_TEMPLATE_CONFIGMAP", "orchestrator-worker")
    configmap = k8s_request("GET", f"/api/v1/namespaces/{namespace}/configmaps/{template_name}")
    template_spec = json.loads(configmap["data"]["job-spec.json"])
    name = f"{template_name}-{task['task_id'][-24:]}-{task['attempts']}"
    job = {"apiVersion": "batch/v1", "kind": "Job", "spec": copy.deepcopy(template_spec)}
    job["metadata"] = {"name": name, "namespace": namespace,
                       "labels": {"app": "orchestrator", "component": "worker",
                                  "task-id": task["task_id"], "config-hash": (task["config_hash"] or "unknown")[:63]}}
    job.pop("status", None)
    job_spec = job.setdefault("spec", {})
    job_spec.pop("suspend", None)
    job_spec.pop("selector", None)
    job_spec.pop("manualSelector", None)
    pod_labels = job_spec["template"].get("metadata", {}).get("labels", {})
    for label in ("controller-uid", "job-name", "batch.kubernetes.io/controller-uid", "batch.kubernetes.io/job-name"):
        pod_labels.pop(label, None)
    job_spec.update({"parallelism": 1, "completions": 1, "backoffLimit": 0,
                     "ttlSecondsAfterFinished": int(os.environ.get("TASK_JOB_TTL_SECONDS_AFTER_FINISHED", "86400"))})
    pod_spec = job_spec["template"]["spec"]
    pod_spec["restartPolicy"] = "Never"
    pod_spec["automountServiceAccountToken"] = False
    pod_spec["volumes"] = [volume for volume in pod_spec.get("volumes", [])
                            if volume.get("name") != "agent-catalog"]
    for template_container in pod_spec.get("containers", []):
        template_container["volumeMounts"] = [mount for mount in template_container.get("volumeMounts", [])
                                               if mount.get("name") != "agent-catalog"]
    if not task["config_hash"] or not re.fullmatch(r"[a-f0-9]{64}", task["config_hash"]):
        raise RuntimeError("task-config-pin-invalid")
    container = next(item for item in pod_spec["containers"] if item["name"] == "coder")
    if any(entry.get("name") in {"CODEFACTORY_AUTH_TOKEN", "REPO_GITHUB_PAT", "GITHUB_TOKEN", "PR_GITHUB_TOKEN",
                                 "GITHUB_AUTH_MODE", "CODEFACTORY_AUTH_MODE"} for entry in container.get("env", [])):
        raise RuntimeError("task-authentication-unsupported")
    assigned_payload = json.loads(task["payload"])
    if assigned_payload.get("repository_auth") != "github-app":
        raise RuntimeError("task-authentication-unsupported")
    assigned_payload["supervisor_plan"] = task["plan"] or ""
    assigned_payload["retry_feedback"] = json.loads(task["retry_feedback"]) if task["retry_feedback"] else None
    env = [entry for entry in container.get("env", []) if entry.get("name") not in {
        "ASSIGNED_TASK_ID", "ASSIGNED_TASK_PAYLOAD", "TASK_CALLBACK_TOKEN", "TASK_REPOSITORY",
        "TASK_ATTEMPT",
        "TASK_CREDENTIAL_EXPIRES_AT", "TASK_REPOSITORY_AUTH",
        "AGENT_CONFIG_VERSION", "AGENT_CONFIG_HASH", "JUDGE_URL", "JUDGE_MODEL",
        "JUDGE_NATIVE_DOWNLOAD", "JUDGE_ACCEPT_THRESHOLD", "OPENAI_API_KEY", "CODER_URL",
        "CODER_MODEL", "CODER_NATIVE_DOWNLOAD", "ACCEPTOR_URL", "ALLOWED_REPOS", "ALLOWED_REPO",
        "TASK_REPO_POLICIES", "WORKER_ROLE", "WORKER_PROMPT_GUIDANCE", "WORKER_ROLE_INSTRUCTIONS"}]
    try:
        task_role = task["role"]
    except (KeyError, IndexError):
        task_role = "coder"
    if task_role not in ("coder", "doc"):
        raise RuntimeError("task-catalog-role-invalid")
    assigned_payload.pop("role", None)
    assigned_payload.pop("task_role", None)
    assigned_payload["task_role"] = task_role
    catalog = yaml.safe_load(runtime["catalog"])
    role_instructions = catalog["roles"][task_role]["instructions"]
    env.extend([
        {"name": "ASSIGNED_TASK_ID", "value": task["task_id"]},
        {"name": "TASK_ATTEMPT", "value": str(task["attempts"])},
        {"name": "ASSIGNED_TASK_PAYLOAD", "value": json.dumps(assigned_payload, sort_keys=True)},
        {"name": "AGENT_CONFIG_VERSION", "value": task["config_version"] or "1"},
        {"name": "AGENT_CONFIG_HASH", "value": task["config_hash"]},
        {"name": "WORKER_ROLE", "value": task_role},
        {"name": "WORKER_ROLE_INSTRUCTIONS", "value": role_instructions},
        {"name": "TASK_REPOSITORY", "value": task["repo"] or ""},
        {"name": "TASK_CREDENTIAL_EXPIRES_AT", "valueFrom": {"secretKeyRef": {
            "name": task["credential_ref"], "key": "expires-at"}}},
        {"name": "TASK_REPOSITORY_AUTH", "valueFrom": {"secretKeyRef": {
            "name": task["credential_ref"], "key": "repository-auth"}}},
        {"name": "TASK_CALLBACK_TOKEN", "valueFrom": {"secretKeyRef": {
            "name": task["credential_ref"], "key": "callback-token"}}},
        {"name": "CODER_URL", "value": runtime["coder_url"]},
        {"name": "CODER_MODEL", "value": runtime["coder_model"]},
        {"name": "CODER_NATIVE_DOWNLOAD", "value": str(runtime.get("coder_native_download", False)).lower()},
        {"name": "ACCEPTOR_URL", "value": runtime["acceptor_url"]},
        {"name": "TASK_REPO_POLICIES", "value": json.dumps(runtime["repo_policies"], sort_keys=True)},
        {"name": "WORKER_PROMPT_GUIDANCE", "value": runtime.get("prompts", {}).get("worker", "")},
    ])
    container["env"] = env
    created = k8s_request("POST", f"/apis/batch/v1/namespaces/{namespace}/jobs", job)
    return created.get("metadata", {}).get("name", name) if created else name