from __future__ import annotations

from types import SimpleNamespace

import pytest

from app.auth import security


def _test_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        security, "SETTINGS", SimpleNamespace(auth_secret="unit-test-only-secret", auth_token_ttl=60)
    )


def test_password_hash_roundtrip() -> None:
    stored = security.hash_password("unit-test-password")
    assert stored.startswith("pbkdf2_sha256$")
    assert security.verify_password("unit-test-password", stored)
    assert not security.verify_password("wrong", stored)


def test_password_verify_rejects_garbage() -> None:
    assert not security.verify_password("x", "not-a-valid-hash")
    assert not security.verify_password("x", "")


def test_token_signing_fails_closed_without_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(security, "SETTINGS", SimpleNamespace(auth_secret="", auth_token_ttl=60))
    with pytest.raises(RuntimeError, match="AUTH_SECRET"):
        security.create_token("user-1", "reviewer")
    assert security.verify_token("anything") is None


def test_token_roundtrip_and_fields(monkeypatch: pytest.MonkeyPatch) -> None:
    _test_secret(monkeypatch)
    token = security.create_token("user-1", "reviewer")
    payload = security.verify_token(token)
    assert payload is not None
    assert payload["user_id"] == "user-1"
    assert payload["role"] == "reviewer"


def test_token_rejects_expired_and_malformed_payloads(monkeypatch: pytest.MonkeyPatch) -> None:
    _test_secret(monkeypatch)
    expired = security.create_token("user-1", "reviewer", ttl=-1)
    assert security.verify_token(expired) is None
    malformed_body = security._b64(b"user-1:reviewer:not-an-integer")
    malformed = f"{malformed_body}.{security._sign('user-1:reviewer:not-an-integer')}"
    assert security.verify_token(malformed) is None


def test_token_rejects_tampering(monkeypatch: pytest.MonkeyPatch) -> None:
    _test_secret(monkeypatch)
    token = security.create_token("user-1", "reviewer")
    body, signature = token.split(".", 1)
    assert security.verify_token(f"{body}x.{signature}") is None
    assert security.verify_token("malformed") is None
