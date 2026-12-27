from __future__ import annotations

import pytest

from app.config import get_settings


def test_authentication_secrets_have_no_built_in_defaults(monkeypatch) -> None:
    monkeypatch.delenv("AUTH_SECRET", raising=False)
    monkeypatch.delenv("AUTH_TOKEN_TTL", raising=False)
    settings = get_settings()
    assert settings.auth_secret == ""
    assert settings.auth_token_ttl == 43_200


def test_non_positive_token_lifetime_is_rejected(monkeypatch) -> None:
    monkeypatch.setenv("AUTH_TOKEN_TTL", "0")
    with pytest.raises(ValueError, match="positive integer"):
        get_settings()
