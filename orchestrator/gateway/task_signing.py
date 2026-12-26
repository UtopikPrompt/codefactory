"""RS256 verification for supervisor-signed task capabilities."""

import hashlib
import json
import os
import time

import jwt
from cryptography.hazmat.primitives import serialization

ALGORITHM = "RS256"
ISSUER = "codefactory-supervisor"
AUDIENCE = "codefactory-gateway"


class SigningError(Exception):
    pass


def _public_key():
    path = os.environ.get("TASK_SIGNING_PUBLIC_KEY_FILE", "/etc/codefactory/task-signing/public.pem")
    try:
        with open(path, "rb") as stream:
            key = serialization.load_pem_public_key(stream.read())
    except (OSError, ValueError, TypeError):
        raise SigningError("task-signing-key-unavailable") from None
    if key.key_size != 3072:
        raise SigningError("task-signing-key-invalid")
    return key


def verify(token, purpose, *, task=None, attempt=None):
    if not isinstance(token, str) or not token or len(token) > 16384:
        raise SigningError("task-signing-token-invalid")
    try:
        claims = jwt.decode(
            token,
            _public_key(),
            algorithms=[ALGORITHM],
            issuer=ISSUER,
            audience=AUDIENCE,
            options={"require": ["iss", "aud", "iat", "exp", "jti", "purpose"]},
        )
    except jwt.PyJWTError:
        raise SigningError("task-signing-token-invalid") from None
    if claims.get("purpose") != purpose:
        raise SigningError("task-signing-purpose-mismatch")
    now = int(time.time())
    if not isinstance(claims.get("iat"), int) or not isinstance(claims.get("exp"), int):
        raise SigningError("task-signing-time-invalid")
    if claims["iat"] > now + 30 or claims["exp"] > now + 3660 or claims["exp"] <= now:
        raise SigningError("task-signing-time-invalid")
    if task is not None and (
        claims.get("task_id") != task["task_id"]
        or claims.get("repo", "").lower() != (task["repo"] or "").lower()
        or claims.get("issue_number") != task["issue"]
    ):
        raise SigningError("task-signing-binding-mismatch")
    if attempt is not None and claims.get("attempt") != attempt:
        raise SigningError("task-signing-attempt-mismatch")
    return claims


def canonical_claims(claims):
    return json.dumps(claims, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def envelope_hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


def supervisor_authorization(header, purpose="supervisor-broker"):
    if not isinstance(header, str) or not header.startswith("Bearer "):
        raise SigningError("supervisor-signature-required")
    return verify(header[7:], purpose)

