"""Integration coverage for opaque task identifiers."""

import hashlib
import http.client
import json
import os
import re
import sqlite3
import subprocess
import sys
import time
import uuid
from pathlib import Path

GATEWAY_DIR = Path(__file__).resolve().parent
REPOSITORY = GATEWAY_DIR.parents[1]
MANAGEMENT_TOKEN = "test-management-token-opaque-001"


def _request(method, path, payload=None, token=None, task_token=None):
    body = json.dumps(payload).encode() if payload is not None else None
    headers = {}
    if body is not None:
        headers["Content-Type"] = "application/json"
    if token is not None:
        headers["Authorization"] = f"token {token}"
    if task_token is not None:
        headers["X-Task-Token"] = task_token
    connection = http.client.HTTPConnection("127.0.0.1", 8000, timeout=3)
    try:
        connection.request(method, path, body=body, headers=headers)
        response = connection.getresponse()
        raw = response.read()
        return response.status, json.loads(raw) if raw else None
    finally:
        connection.close()


def _gateway_environment(tmp_path):
    chart_files = REPOSITORY / "helm/orchestrator/files"
    catalog = (chart_files / "agent-catalog.yaml").read_text()
    catalog_schema = (chart_files / "agent-catalog.schema.json").read_text()
    runtime = json.dumps({
        "version": "1",
        "catalog": catalog,
        "coder_model": "coder-model",
        "judge_model": "judge-model",
        "coder_native_download": False,
        "judge_native_download": False,
        "prompts": {"worker": "", "planner": "", "judge": ""},
    })
    environment = os.environ.copy()
    for name in list(environment):
        if name.startswith(("GITHUB_", "CODEFACTORY_AUTH_")):
            environment.pop(name)
    environment.update({
        "AGENT_CONFIG_HASH": hashlib.sha256((catalog + catalog_schema + runtime).encode()).hexdigest(),
        "AGENT_CONFIG_VERSION": "1",
        "AGENT_CATALOG_YAML": catalog,
        "AGENT_CATALOG_SCHEMA_JSON": catalog_schema,
        "AGENT_RUNTIME_CONFIG_JSON": runtime,
        "GATEWAY_TRANSPORT_MODE": "local-http",
        "GITHUB_APP_ID": "1",
        "GITHUB_APP_PRIVATE_KEY_FILE": str(tmp_path / "unused-private-key.pem"),
        "GITHUB_OIDC_AUDIENCE": "https://gateway.test/tasks",
        "GITHUB_REPOSITORY_POLICIES": "[]",
        "GITHUB_WORKFLOW_POLICY": json.dumps({
            "ref": "refs/heads/main",
            "workflow": ".github/workflows/drain.yaml",
            "events": ["issues"],
        }),
        "MANAGEMENT_SERVICE_TOKEN": MANAGEMENT_TOKEN,
        "SUPERVISOR_AUTH_TOKEN": "test-supervisor-token-opaque-01",
        "TASK_DB_PATH": str(tmp_path / "tasks.sqlite3"),
    })
    return environment


def _wait_until_ready(process):
    for _ in range(50):
        if process.poll() is not None:
            raise AssertionError(f"gateway exited with {process.returncode}")
        try:
            status, body = _request("GET", "/healthz")
            if status == 200 and body == {"status": "ok"}:
                return
        except OSError:
            pass
        time.sleep(0.05)
    raise AssertionError("gateway did not become ready")


def test_gateway_uses_only_exact_opaque_task_ids(tmp_path):
    environment = _gateway_environment(tmp_path)
    process = subprocess.Popen(
        [sys.executable, "server.py"],
        cwd=GATEWAY_DIR,
        env=environment,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    try:
        _wait_until_ready(process)
        assert _request("GET", "/api/v1/tasks", token=MANAGEMENT_TOKEN)[0] == 200

        task_id = uuid.uuid4().hex
        callback = "real-callback-token"
        with sqlite3.connect(environment["TASK_DB_PATH"]) as database:
            rows = (
                (task_id, "org/repo", 2),
                ("2", "org/repo", 2),
            )
            database.executemany(
                """INSERT INTO tasks(task_id,repo,issue,status,payload,callback_hash)
                   VALUES(?,?,?,?,?,?)""",
                [
                    (
                        stored_id,
                        repo,
                        issue,
                        "running",
                        json.dumps({
                            "repo": repo,
                            "issue_number": issue,
                            "task_id": stored_id,
                            "repository_auth": "github-app",
                        }),
                        hashlib.sha256(callback.encode()).hexdigest(),
                    )
                    for stored_id, repo, issue in rows
                ],
            )

        spawn = {
            "repo": "org/other",
            "issue_number": 7,
            "task_id": "caller-selected-id",
        }
        assert _request(
            "POST", "/api/v1/tasks/spawn", spawn, token=MANAGEMENT_TOKEN
        )[0] == 400
        nested_spawn = {
            "name": "drain",
            "ref": "refs/heads/main",
            "payload": {
                "repo": "org/other",
                "issue_number": 8,
                "task_id": "caller-selected-nested-id",
            },
        }
        assert _request(
            "POST", "/api/v1/tasks/spawn", nested_spawn, token=MANAGEMENT_TOKEN
        )[0] == 400
        with sqlite3.connect(environment["TASK_DB_PATH"]) as database:
            assert database.execute("SELECT COUNT(*) FROM tasks").fetchone()[0] == 2

        assert _request(
            "GET", "/api/v1/tasks/2?repo=org%2Frepo", token=MANAGEMENT_TOKEN
        )[0] == 400
        detail = _request(
            "GET", f"/api/v1/tasks/{task_id}", token=MANAGEMENT_TOKEN
        )
        assert detail[0] == 200
        assert detail[1]["task_id"] == task_id
        assert re.fullmatch(r"[0-9a-f]{32}", detail[1]["task_id"])
        assert uuid.UUID(hex=detail[1]["task_id"]).hex == detail[1]["task_id"]
        assert uuid.UUID(hex=detail[1]["task_id"]).version == 4
        assert detail[1]["issue_number"] == 2

        mismatched = {
            "task_id": 2,
            "repo": "org/repo",
            "issue_number": 2,
            "status": "candidate_failed",
            "error": "validation-failed",
            "attempt": 1,
        }
        assert _request(
            "POST", f"/api/v1/tasks/{task_id}", mismatched, task_token=callback
        )[0] == 400
        with sqlite3.connect(environment["TASK_DB_PATH"]) as database:
            assert database.execute(
                "SELECT result FROM tasks WHERE task_id=?", (task_id,)
            ).fetchone()[0] is None

        result = {**mismatched, "task_id": task_id}
        assert _request(
            "POST", f"/api/v1/tasks/{task_id}", result, task_token=callback
        )[0] == 200
        with sqlite3.connect(environment["TASK_DB_PATH"]) as database:
            stored = database.execute(
                "SELECT task_id,issue,result FROM tasks WHERE task_id=?", (task_id,)
            ).fetchone()
        assert stored[:2] == (task_id, 2)
        assert json.loads(stored[2]) == result
    finally:
        process.terminate()
        try:
            output, _ = process.communicate(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            output, _ = process.communicate()
        if process.returncode not in (-15, 0):
            raise AssertionError(output)
