import base64
import hashlib
import json
import os
import re
import secrets
import time
from pathlib import Path
from typing import Annotated
from urllib.parse import urlencode, urlsplit

import httpx
import jwt
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from fastapi.security import HTTPBasic

TASK_FIELDS = ("task_id", "repo", "issue_number", "status", "lifecycle", "credential_cleanup",
               "role", "retry_of", "retry_task_id", "attempts", "config_version", "config_hash")
REPOSITORY = re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+")
TASK_ID = re.compile(r"[0-9a-f]{32}")
JOB_NAME = re.compile(r"[a-z0-9](?:[-a-z0-9.]{0,61}[a-z0-9])?")
DIAGNOSTIC_TEXT = re.compile(r"[A-Za-z0-9][A-Za-z0-9 .,:;_()'/-]{0,499}")


def create_app(settings=None, transport=None, signing_keys=None, github_transport=None):
    settings = dict(os.environ if settings is None else settings)
    if {"GITHUB_AUTH_MODE", "CODEFACTORY_AUTH_MODE", "CODEFACTORY_AUTH_TOKEN", "MANAGEMENT_REPOSITORIES_FILE",
        "REPO_GITHUB_PAT", "PR_GITHUB_TOKEN", "GITHUB_TOKEN"}.intersection(settings) or any(
            name.startswith(("GITHUB_AUTH_", "GITHUB_APP_", "GITHUB_OIDC_", "GITHUB_REPOSITORY_", "CODEFACTORY_AUTH_"))
            and name != "GITHUB_REPOSITORY_POLICIES" for name in settings):
        raise ValueError("repository-authentication-configuration-invalid")
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    issuer = settings.get("MANAGEMENT_OIDC_ISSUER", "")
    audience = settings.get("MANAGEMENT_OIDC_AUDIENCE", "")
    jwks_url = settings.get("MANAGEMENT_OIDC_JWKS_URL", "")
    subjects = set(filter(None, settings.get("MANAGEMENT_ALLOWED_SUBJECTS", "").split(",")))
    origin = settings.get("MANAGEMENT_PUBLIC_ORIGIN", "")
    auth_mode = settings.get("MANAGEMENT_AUTH_MODE", "admin")
    admin_username = settings.get("MANAGEMENT_ADMIN_USERNAME", "admin")
    admin_password = settings.get("MANAGEMENT_ADMIN_PASSWORD", "")
    basic = HTTPBasic(auto_error=False, realm="Code Factory Admin")
    github_sessions = {}
    github_states = {}
    github_client = settings.get("MANAGEMENT_GITHUB_CLIENT_ID", "")
    github_secret = settings.get("MANAGEMENT_GITHUB_CLIENT_SECRET", "")
    callback = origin + "/auth"
    keys = signing_keys
    if keys is None and jwks_url.startswith("https://"):
        keys = jwt.PyJWKClient(jwks_url, timeout=5)

    async def identity(request: Request):
        if auth_mode == "admin":
            if (not origin or not admin_username or len(admin_password) < 8
                    or re.search(r"[<>\s]", admin_password)
                    or not re.search(r"[^A-Za-z0-9<>\s]", admin_password)):
                raise HTTPException(503, "admin-not-configured")
            credentials = await basic(request)
            if credentials is not None:
                username_valid = secrets.compare_digest(credentials.username.encode(), admin_username.encode())
                password_valid = secrets.compare_digest(credentials.password.encode(), admin_password.encode())
                if username_valid and password_valid:
                    return admin_username
            raise HTTPException(401, "identity-required", headers={"WWW-Authenticate": 'Basic realm="Code Factory Admin"'})
        if auth_mode != "oidc":
            raise HTTPException(503, "identity-not-configured")
        if not (issuer.startswith("https://") and audience and keys and subjects and origin):
            raise HTTPException(503, "identity-not-configured")
        authorization = request.headers.get("authorization", "")
        if not authorization.startswith("Bearer ") or len(authorization) > 16384:
            raise HTTPException(401, "identity-required")
        token = authorization[7:]
        try:
            key = keys.get_signing_key_from_jwt(token).key
            claims = jwt.decode(token, key, algorithms=["RS256"], audience=audience, issuer=issuer,
                                options={"require": ["exp", "iat", "sub", "iss", "aud"]})
        except (jwt.PyJWTError, ValueError, OSError):
            raise HTTPException(401, "identity-invalid") from None
        if claims["sub"] not in subjects:
            raise HTTPException(403, "operator-not-authorized")
        return claims["sub"]

    @app.middleware("http")
    async def security_headers(request, call_next):
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self'; style-src 'self'; font-src 'self'; "
            "img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
        return response

    def repositories():
        try:
            policies = json.loads(settings.get("GITHUB_REPOSITORY_POLICIES", "[]"))
            if not isinstance(policies, list):
                raise TypeError()
            names = [policy["repository"] for policy in policies]
            if any(not isinstance(repo, str) or not REPOSITORY.fullmatch(repo)
                   or any(part in (".", "..") for part in repo.split("/")) for repo in names):
                raise ValueError()
            return names
        except (ValueError, KeyError, TypeError):
            raise HTTPException(503, "repository-policy-not-configured") from None

    def same_origin(request):
        if request.headers.get("origin") != origin or request.headers.get("x-management-request") != "1":
            raise HTTPException(403, "same-origin-request-required")

    async def config_draft(request):
        same_origin(request)
        if request.headers.get("content-type", "").split(";")[0] != "application/json":
            raise HTTPException(415, "json-required")
        body = bytearray()
        async for chunk in request.stream():
            body.extend(chunk)
            if len(body) > 8192:
                raise HTTPException(413, "request-too-large")
        try:
            payload = json.loads(body)
        except (ValueError, UnicodeDecodeError):
            raise HTTPException(400, "invalid-config-draft") from None
        if not isinstance(payload, dict) or set(payload) != {"expected_hash", "models", "prompts"}:
            raise HTTPException(400, "invalid-config-draft")
        return payload

    def github_token(request, subject):
        now = time.time()
        for session_id, session in list(github_sessions.items()):
            if session["expires"] <= now:
                github_sessions.pop(session_id, None)
        session = github_sessions.get(request.cookies.get("__Host-github-session", ""))
        if not session or session["subject"] != subject:
            raise HTTPException(401, "github-sign-in-required")
        return session["token"]

    @app.get("/management/api/github/session")
    def github_session(request: Request, subject: Annotated[str, Depends(identity)]):
        try:
            github_token(request, subject)
            connected = True
        except HTTPException:
            connected = False
        return {"connected": connected, "configured": bool(github_client and github_secret)}

    @app.post("/management/api/github/connect")
    def github_connect(request: Request, subject: Annotated[str, Depends(identity)]):
        same_origin(request)
        if not github_client or not github_secret or not origin.startswith("https://"):
            raise HTTPException(503, "github-login-not-configured")
        now = time.time()
        for state, entry in list(github_states.items()):
            if entry["expires"] <= now:
                github_states.pop(state, None)
        if len(github_states) >= 1000:
            raise HTTPException(503, "github-login-busy")
        state, verifier = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
        github_states[state] = {"subject": subject, "verifier": verifier, "expires": now + 300}
        challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
        response = JSONResponse({"authorization_url": "https://github.com/login/oauth/authorize?" + urlencode({
            "client_id": github_client, "redirect_uri": callback, "state": state,
            "code_challenge": challenge, "code_challenge_method": "S256"})})
        response.set_cookie("__Host-github-state", state, max_age=300, secure=True, httponly=True, samesite="lax", path="/")
        return response

    @app.get("/auth")
    async def github_callback(request: Request, subject: Annotated[str, Depends(identity)]):
        state = request.query_params.get("state", "")
        entry = github_states.pop(state, None)
        if (not entry or entry["expires"] <= time.time() or entry["subject"] != subject
                or not secrets.compare_digest(state, request.cookies.get("__Host-github-state", ""))
                or not request.query_params.get("code") or len(request.query_params["code"]) > 1024):
            raise HTTPException(403, "github-login-invalid")
        try:
            async with httpx.AsyncClient(transport=github_transport, timeout=10, follow_redirects=False) as client:
                result = await client.post("https://github.com/login/oauth/access_token", headers={"Accept": "application/json"},
                                           json={"client_id": github_client, "client_secret": github_secret,
                                                 "code": request.query_params["code"], "redirect_uri": callback,
                                                 "code_verifier": entry["verifier"]})
            result.raise_for_status()
            grant = result.json()
            token = grant["access_token"]
            if (not isinstance(token, str) or not token.startswith("ghu_") or len(token) > 4096
                    or any(char.isspace() for char in token) or grant.get("token_type", "").lower() != "bearer"):
                raise ValueError()
            expires = min(int(grant.get("expires_in", 3600)), 3600)
            if expires <= 0:
                raise ValueError()
        except (httpx.HTTPError, ValueError, KeyError, TypeError, AttributeError):
            raise HTTPException(403, "github-login-failed") from None
        for session_id, session in list(github_sessions.items()):
            if session["expires"] <= time.time():
                github_sessions.pop(session_id, None)
        if len(github_sessions) >= 1000:
            raise HTTPException(503, "github-login-busy")
        github_sessions.pop(request.cookies.get("__Host-github-session", ""), None)
        session_id = secrets.token_urlsafe(32)
        github_sessions[session_id] = {"subject": subject, "token": token, "expires": time.time() + expires}
        response = RedirectResponse("/#/tasks", status_code=303)
        response.set_cookie("__Host-github-session", session_id, max_age=expires, secure=True, httponly=True, samesite="lax", path="/")
        response.delete_cookie("__Host-github-state", secure=True, httponly=True, samesite="lax", path="/")
        return response

    @app.post("/management/api/github/disconnect")
    def github_disconnect(request: Request, subject: Annotated[str, Depends(identity)]):
        same_origin(request)
        github_sessions.pop(request.cookies.get("__Host-github-session", ""), None)
        response = JSONResponse({"connected": False})
        response.delete_cookie("__Host-github-session", secure=True, httponly=True, samesite="lax", path="/")
        return response

    async def gateway(method, path, *, params=None, payload=None, user_token=None):
        base = settings.get("MANAGEMENT_GATEWAY_URL", "")
        token = settings.get("MANAGEMENT_SERVICE_TOKEN", "")
        parsed = urlsplit(base)
        local = parsed.hostname in ("127.0.0.1", "localhost", "::1")
        if (not token or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment
                or (parsed.scheme != "https" and not (parsed.scheme == "http" and local))):
            raise HTTPException(503, "gateway-not-configured")
        headers = {"Authorization": "token " + token}
        if user_token:
            headers["X-GitHub-User-Token"] = user_token
        try:
            async with httpx.AsyncClient(transport=transport, timeout=35, follow_redirects=False) as client:
                response = await client.request(method, base.rstrip("/") + path, params=params,
                                                json=payload, headers=headers)
            if response.status_code not in (200, 202):
                status = response.status_code if response.status_code in (400, 403, 404, 409) else 502
                raise HTTPException(status, "gateway-request-rejected" if status != 502 else "gateway-unavailable")
            return response.status_code, response.json()
        except (httpx.HTTPError, ValueError):
            raise HTTPException(502, "gateway-unavailable") from None

    def task_summary(task):
        summary = {field: task[field] for field in TASK_FIELDS if field in task}
        for field in ("task_id", "retry_of", "retry_task_id"):
            value = summary.get(field)
            if value is not None and (
                not isinstance(value, str) or not TASK_ID.fullmatch(value)
            ):
                raise HTTPException(502, "gateway-task-id-invalid")
        if "role" in summary and summary["role"] not in ("coder", "doc"):
            summary["role"] = None
        return summary

    def task_execution(data):
        result = data.get("result")
        result = result if isinstance(result, dict) else {}
        validation = result.get("validation")
        validation = validation if isinstance(validation, dict) else {}
        job = data.get("job")
        job_name = job.get("name") if isinstance(job, dict) else None
        error = result.get("error")
        if (not isinstance(error, str) or not DIAGNOSTIC_TEXT.fullmatch(error.strip())
                or re.search(r"https?://|bearer\s|gh[pousr]_|-----BEGIN|(?<![A-Za-z0-9])[A-Za-z0-9]{32,}(?![A-Za-z0-9])",
                             error, re.IGNORECASE)):
            error = None
        return {
            "job_name": job_name if isinstance(job_name, str) and JOB_NAME.fullmatch(job_name) else None,
            "worker_status": result.get("status") if result.get("status") in ("candidate", "candidate_failed") else None,
            "validation_status": validation.get("status") if validation.get("status") in ("passed", "failed", "not-run") else None,
            "error": error.strip() if error else None,
            "report_failed": result.get("report_failed") is True,
        }

    def task_coordination(data):
        stored = data.get("coordination")
        stored = stored if isinstance(stored, dict) else {}
        feedback = stored.get("latest_feedback")
        safe_feedback = None
        if (isinstance(feedback, dict) and feedback.get("stage") in ("supervisor", "worker", "judge")
                and type(feedback.get("attempt")) is int and 1 <= feedback["attempt"] <= 8):
            topics = feedback.get("review_topics")
            safe_feedback = {
                "stage": feedback["stage"], "attempt": feedback["attempt"],
                "review_topics": [topic for topic in ("tests", "correctness", "security", "scope", "patch-integrity")
                                  if isinstance(topics, list) and topic in topics],
            }
        result = data.get("result")
        score = result.get("score") if isinstance(result, dict) else None
        return {
            "plan_recorded": stored.get("plan_recorded") is True,
            "latest_feedback": safe_feedback,
            "judge_score": score if type(score) in (int, float) and 0 <= score <= 1 else None,
        }


    def safe_failure_details(details):
        allowed_codes = {
            "validation": {"nonzero-exit"},
            "execution": {"timeout", "os-error", "json-error", "http-error", "unexpected"},
            "worker-edit-filter": {"no-op-edit"},
            "judge": {"review-rejected"},
        }
        if not isinstance(details, dict):
            return None
        stage, code = details.get("stage"), details.get("code")
        if (not isinstance(stage, str) or not isinstance(code, str)
                or stage not in allowed_codes or code not in allowed_codes[stage]):
            return None
        if stage == "judge":
            summary = details.get("summary")
            if (not isinstance(summary, str) or not 1 <= len(summary) <= 500
                    or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 ,.;:!?()'-]*", summary)
                    or re.search(r"https?://|bearer|api[-_ ]?key|token|password|secret|credential|private",
                                 summary, re.IGNORECASE)
                    or re.search(r"[A-Z0-9]{32,}", summary)):
                return None
            return {"stage": "judge", "code": "review-rejected", "summary": summary}
        safe = {"stage": stage, "code": code}
        for key, maximum in (("exit_status", 255), ("duration_ms", 600000), ("output_bytes", 65536)):
            value = details.get(key)
            minimum = -maximum if key == "exit_status" else 0
            if type(value) is int and minimum <= value <= maximum:
                safe[key] = value
        rejections = safe_edit_rejections(details.get("edit_rejections"))
        if stage == "worker-edit-filter":
            return ({"stage": stage, "code": code, "edit_rejections": rejections}
                    if code == "no-op-edit" and rejections else None)
        if stage == "validation" and rejections:
            safe["edit_rejections"] = rejections
        return safe

    def safe_edit_rejections(rejections):
        if not isinstance(rejections, list) or not 1 <= len(rejections) <= 8:
            return None
        safe, indexes = [], set()
        for rejection in rejections:
            if not isinstance(rejection, dict):
                return None
            stage, reason = rejection.get("stage"), rejection.get("reason")
            index, path = rejection.get("edit_index"), rejection.get("path")
            if (stage != "worker-edit-filter" or reason != "no-op-edit"
                    or type(index) is not int or not 0 <= index < 8 or index in indexes
                    or not isinstance(path, str) or not path or len(path) > 256 or not path.isprintable()
                    or path.startswith("/") or "\\" in path
                    or any(part in ("", ".", "..") for part in path.split("/"))
                    ):
                return None
            indexes.add(index)
            safe.append({"stage": stage, "reason": reason, "edit_index": index, "path": path})
        return safe

    def task_events(data):
        events = data.get("events")
        if not isinstance(events, list):
            return None
        reasons = {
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
            "judge-rejected",
        }
        topics = ("tests", "correctness", "security", "scope", "patch-integrity")
        safe_events = []
        for event in events[-128:]:
            if not isinstance(event, dict):
                continue
            timestamp = event.get("timestamp")
            attempt = event.get("attempt")
            if (type(timestamp) not in (int, float) or not 0 < timestamp < 100000000000
                    or type(attempt) is not int or not 1 <= attempt <= 8):
                continue
            actor = event.get("actor")
            action = event.get("action")
            outcome = event.get("outcome")
            reason = event.get("reason")
            details = safe_failure_details(event.get("failure_details"))
            if (details and details.get("stage") == "judge"
                    and (actor != "judge" or action != "review" or outcome != "rejected" or reason != "judge-rejected")):
                details = None
            if (details and details.get("stage") == "worker-edit-filter"
                    and (actor != "worker" or action != "candidate" or outcome not in ("failed", "returned"))):
                details = None
            safe_events.append({
                "timestamp": timestamp,
                "attempt": attempt,
                "actor": event.get("actor") if event.get("actor") in ("supervisor", "worker", "judge") else "supervisor",
                "action": event.get("action") if event.get("action") in ("claim", "plan", "dispatch", "candidate", "review", "publish", "task") else "task",
                "outcome": event.get("outcome") if event.get("outcome") in (
                    "started", "recorded", "reused", "dispatched", "returned", "failed", "accepted", "rejected", "retrying", "completed") else "recorded",
                "reason": event.get("reason") if event.get("reason") in reasons else None,
                "validation_status": event.get("validation_status") if event.get("validation_status") in ("passed", "failed", "not-run") else None,
                "score": event.get("score") if type(event.get("score")) in (int, float) and 0 <= event["score"] <= 1 else None,
                "review_topics": [topic for topic in topics if isinstance(event.get("review_topics"), list)
                                  and topic in event["review_topics"]],
                "failure_details": details,
            })
        return safe_events

    @app.get("/healthz")
    def health():
        return {"status": "ok"}

    @app.get("/management/api/session")
    def session(subject: Annotated[str, Depends(identity)]):
        return {"subject": subject}

    @app.get("/management/api/repositories", dependencies=[Depends(identity)])
    def repository_names():
        return {"repositories": sorted(repositories())}

    @app.get("/management/api/tasks", dependencies=[Depends(identity)])
    async def tasks(request: Request):
        if set(request.query_params) - {"repo", "status", "limit", "offset"}:
            raise HTTPException(400, "invalid-query")
        _, data = await gateway("GET", "/api/v1/tasks", params=list(request.query_params.multi_items()))
        return {"tasks": [task_summary(task) for task in data["tasks"]],
                "total": data["total"], "limit": data["limit"], "offset": data["offset"]}

    @app.get("/management/api/tasks/{task_id}", dependencies=[Depends(identity)])
    async def task(task_id: str):
        if not TASK_ID.fullmatch(task_id):
            raise HTTPException(400, "invalid-task-id")
        _, data = await gateway("GET", "/api/v1/tasks/" + task_id)
        summary = task_summary(data)
        summary["execution"] = task_execution(data)
        summary["coordination"] = task_coordination(data)
        summary["events"] = task_events(data)
        result = data.get("result")
        pr_url = result.get("pr_url") if isinstance(result, dict) else None
        repo = data.get("repo")
        summary["pr_url"] = pr_url if (isinstance(pr_url, str) and isinstance(repo, str) and re.fullmatch(
            r"https://github\.com/" + re.escape(repo) + r"/pull/[1-9][0-9]*", pr_url, re.IGNORECASE)) else None
        return summary

    @app.post("/management/api/tasks")
    async def submit(request: Request, subject: Annotated[str, Depends(identity)]):
        if request.headers.get("origin") != origin or request.headers.get("x-management-request") != "1":
            raise HTTPException(403, "same-origin-request-required")
        if request.headers.get("content-type", "").split(";")[0] != "application/json":
            raise HTTPException(415, "json-required")
        body = bytearray()
        async for chunk in request.stream():
            body.extend(chunk)
            if len(body) > 4096:
                raise HTTPException(413, "request-too-large")
        try:
            payload = json.loads(body)
        except (ValueError, UnicodeDecodeError):
            raise HTTPException(400, "invalid-submission") from None
        if (not isinstance(payload, dict) or set(payload) != {"repo", "issue_number"}
                or not isinstance(payload["repo"], str) or not REPOSITORY.fullmatch(payload["repo"])
                or type(payload["issue_number"]) is not int or not 1 <= payload["issue_number"] <= 2147483647):
            raise HTTPException(400, "invalid-submission")
        allowed = repositories()
        repo = next((repo for repo in allowed if repo.lower() == payload["repo"].lower()), None) if allowed else payload["repo"]
        if repo is None:
            raise HTTPException(403, "repository-not-authorized")
        user_token = github_token(request, subject)
        status, data = await gateway("POST", "/api/v1/tasks/spawn",
                                     payload={"repo": repo, "issue_number": payload["issue_number"]}, user_token=user_token)
        return JSONResponse(task_summary(data), status_code=status)

    @app.get("/management/api/config", dependencies=[Depends(identity)])
    async def config():
        _, active = await gateway("GET", "/api/v1/config")
        return {**active, "source": "Durable task config"}

    @app.post("/management/api/config/validate")
    async def validate_config(request: Request, subject: Annotated[str, Depends(identity)]):
        draft = await config_draft(request)
        _, result = await gateway("POST", "/api/v1/config/validate", payload=draft)
        return result

    @app.post("/management/api/config/apply")
    async def apply_config(request: Request, subject: Annotated[str, Depends(identity)]):
        draft = await config_draft(request)
        _, result = await gateway("POST", "/api/v1/config/apply", payload={"draft": draft, "actor": subject})
        return result

    @app.get("/{path:path}", dependencies=[Depends(identity)])
    def frontend(path: str):
        if path.startswith(("management/api/", "api/")):
            raise HTTPException(404, "not-found")
        root = Path(settings.get("MANAGEMENT_STATIC_DIR", "ui/dist")).resolve()
        requested = (root / path).resolve()
        if not requested.is_relative_to(root):
            raise HTTPException(404, "not-found")
        asset = requested if requested.is_file() else root / "index.html"
        if not asset.is_file():
            raise HTTPException(503, "frontend-not-built")
        return FileResponse(asset)

    return app