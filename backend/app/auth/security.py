"""Password hashing (PBKDF2) and HMAC-signed bearer tokens — Python stdlib only.

No third-party crypto dependency. Passwords are stored as
``pbkdf2_sha256$<iterations>$<salt_hex>$<hash_hex>``; tokens are
``base64url(payload).base64url(hmac_sha256(secret, payload))`` where payload is
``<user_id>:<role>:<expiry_epoch>``.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time

from ..config import SETTINGS

_PBKDF2_ITERATIONS = 240_000


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, _PBKDF2_ITERATIONS)
    return f"pbkdf2_sha256${_PBKDF2_ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algorithm, iterations, salt_hex, digest_hex = stored.split("$")
        if algorithm != "pbkdf2_sha256":
            return False
        rounds = int(iterations)
        if not 1 <= rounds <= 2_000_000:
            return False
        expected = bytes.fromhex(digest_hex)
        salt = bytes.fromhex(salt_hex)
        if len(salt) != 16 or len(expected) != hashlib.sha256().digest_size:
            return False
        candidate = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, rounds)
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(candidate, expected)


def _b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _unb64(text: str) -> bytes:
    padding = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode(text + padding)


def _sign(payload: str) -> str:
    if not SETTINGS.auth_secret:
        raise RuntimeError("AUTH_SECRET must be configured before issuing or verifying tokens")
    signature = hmac.new(
        SETTINGS.auth_secret.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256
    ).digest()
    return _b64(signature)


def create_token(user_id: str, role: str, ttl: int | None = None) -> str:
    expiry = int(time.time()) + (ttl if ttl is not None else SETTINGS.auth_token_ttl)
    payload = f"{user_id}:{role}:{expiry}"
    body = _b64(payload.encode("utf-8"))
    return f"{body}.{_sign(payload)}"


def verify_token(token: str) -> dict | None:
    """Return ``{"user_id", "role", "exp"}`` if the token is valid and unexpired."""
    if not SETTINGS.auth_secret:
        return None
    try:
        body, signature = token.split(".", 1)
        payload = _unb64(body).decode("utf-8")
        user_id, role, expiry = payload.rsplit(":", 2)
        expires_at = int(expiry)
    except (ValueError, UnicodeDecodeError):
        return None
    if not hmac.compare_digest(signature, _sign(payload)):
        return None
    if expires_at < int(time.time()):
        return None
    return {"user_id": user_id, "role": role, "exp": expires_at}


def token_payload(user: dict) -> str:
    """Compact JSON of the non-sensitive user fields (handy for logging/debug)."""
    return json.dumps(
        {key: user.get(key) for key in ("user_id", "username", "role")}, ensure_ascii=False
    )
