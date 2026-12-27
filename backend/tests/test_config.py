from __future__ import annotations

from app.config import get_settings


def test_authentication_secrets_have_no_built_in_defaults(monkeypatch) -> None:
    monkeypatch.delenv("AUTH_SECRET", raising=False)
    settings = get_settings()
    assert settings.auth_secret == ""
