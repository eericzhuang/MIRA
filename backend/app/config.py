"""Minimal configuration for the curated token-security primitives."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(REPOSITORY_ROOT / ".env")


@dataclass(frozen=True)
class Settings:
    auth_secret: str = ""
    auth_token_ttl: int = 43_200


def get_settings() -> Settings:
    """Read token settings; never provide a built-in signing secret."""
    ttl = int(os.getenv("AUTH_TOKEN_TTL", "43200"))
    if ttl < 1:
        raise ValueError("AUTH_TOKEN_TTL must be a positive integer")
    return Settings(
        auth_secret=os.getenv("AUTH_SECRET", "").strip(),
        auth_token_ttl=ttl,
    )


SETTINGS = get_settings()
