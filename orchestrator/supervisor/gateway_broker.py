"""Signed HTTP broker used by the supervisor; the gateway owns task SQLite."""

import json
import os
import urllib.error
import urllib.request

from task_signing import broker_authorization, sign


class BrokerError(RuntimeError):
    pass


class GatewayBroker:
    def __init__(self, base_url, opener=None):
        if not isinstance(base_url, str) or not base_url.startswith("https://"):
            raise BrokerError("gateway-broker-origin-invalid")
        self.base_url = base_url.rstrip("/")
        self.opener = opener or urllib.request.build_opener()

    def _request(self, method, path, body=None, authorization=None):
        data = json.dumps(body, sort_keys=True).encode() if body is not None else None
        request = urllib.request.Request(
            self.base_url + path, data=data, method=method,
            headers={
                "Authorization": authorization or broker_authorization(),
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
        )
        try:
            with self.opener.open(request, timeout=30) as response:
                raw = response.read(1048577)
                if len(raw) > 1048576:
                    raise BrokerError("gateway-broker-response-too-large")
                return response.status, json.loads(raw) if raw else None
        except urllib.error.HTTPError as error:
            detail = error.read(1048576).decode("utf-8", "replace")
            raise BrokerError(f"gateway-broker-http-{error.code}:{detail[:200]}") from None
        except (OSError, ValueError):
            raise BrokerError("gateway-broker-unavailable") from None

    def reserve(self, owner, max_active_tasks):
        status, body = self._request("POST", "/api/v1/supervisor/tasks/reserve", {
            "owner": owner, "max_active_tasks": max_active_tasks,
        })
        return body.get("task") if status == 200 else None

    def state(self, task_id):
        _, body = self._request("GET", f"/api/v1/supervisor/tasks/{task_id}/state")
        return body

    def seal(self, task, owner):
        envelope, _ = sign(
            "task-capability",
            task_id=task["task_id"],
            repo=task["repo"],
            issue_number=task["issue"],
            attempt=task["attempts"],
        )
        _, body = self._request("POST", "/api/v1/supervisor/tasks/seal", {
            "task_id": task["task_id"], "owner": owner, "attempt": task["attempts"],
            "envelope": envelope,
        })
        return body["envelope"] if "envelope" in body else envelope

    def joback(self, task, owner, job):
        _, body = self._request("POST", "/api/v1/supervisor/tasks/joback", {
            "task_id": task["task_id"], "owner": owner, "attempt": task["attempts"],
            "job": {"name": job},
        })
        return body

    def transition(self, task, owner, updates=None, event=None, requeue=False):
        payload = {
            "owner": owner,
            "attempt": task["attempts"],
            "updates": updates or {},
        }
        if event:
            payload["event"] = event
        if requeue:
            payload["requeue"] = True
        return self._request(
            "POST", f"/api/v1/supervisor/tasks/{task['task_id']}/transition", payload)[1]

    def repository_broker(self, task, owner):
        authorization = broker_authorization()
        return self._request(
            "POST", f"/api/v1/supervisor/tasks/{task['task_id']}/broker",
            {"owner": owner, "attempt": task["attempts"]}, authorization=authorization,
        )[1]

    @classmethod
    def from_environment(cls):
        return cls(os.environ.get("ACCEPTOR_URL", ""))
