"""RS256 signing for the supervisor's persisted task capability."""

import json
import os
import time
import uuid

import jwt
from cryptography.hazmat.primitives import serialization

ALGORITHM = "RS256"
ISSUER = "codefactory-supervisor"
AUDIENCE = "codefactory-gateway"


def _private_key():
    path = os.environ.get("TASK_SIGNING_PRIVATE_KEY_FILE", "/etc/codefactory/task-signing/private.pem")
    try:
        with open(path, "rb") as stream:
            key = serialization.load_pem_private_key(stream.read(), password=None)
    except (OSError, ValueError, TypeError):
        raise RuntimeError("task-signing-key-unavailable") from None
    if key.key_size != 3072:
        raise RuntimeError("task-signing-key-invalid")
    return key


def sign(purpose, **claims):
    now = int(time.time())
    payload = {
        "iss": ISSUER,
        "aud": AUDIENCE,
        "iat": now,
        "exp": now + 900,
        "jti": uuid.uuid4().hex,
        "purpose": purpose,
        **claims,
    }
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()
    return jwt.encode(payload, _private_key(), algorithm=ALGORITHM, headers={"typ": "JWT"}), canonical


def broker_authorization():
    return "Bearer " + sign("supervisor-broker")[0]
