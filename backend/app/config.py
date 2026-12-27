"""Runtime configuration.

Reads the Qwen key from the repo-root .env (QWEN_API_KEY), targeting the
Alibaba Cloud Model Studio (DashScope) OpenAI-compatible endpoint, Beijing region.

Nothing here makes a network call; importing this module is cheap and safe.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

# backend/app/config.py -> repo root is two parents up from this file's dir.
REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = Path(__file__).resolve().parents[1]

# Load the repo-root .env (where QWEN_API_KEY lives). Does not override real env vars.
load_dotenv(REPO_ROOT / ".env")

# All source and generated datasets live below one repository-level data root.
# MIRA_DATA_ROOT may be absolute or relative to the repository root.
_data_root = Path(os.getenv("MIRA_DATA_ROOT", "data")).expanduser()
DATA_ROOT = (_data_root if _data_root.is_absolute() else REPO_ROOT / _data_root).resolve()
EHR_DATA_DIR = DATA_ROOT / "data_format_0713"
CASES_DIR = DATA_ROOT / "cases"
ENTITY_REVIEWS_DIR = DATA_ROOT / "entity_reviews"
KNOWLEDGE_DIR = DATA_ROOT / "knowledge"

# Beijing region OpenAI-compatible base URL. International is
# https://dashscope-intl.aliyuncs.com/compatible-mode/v1
BEIJING_BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"


def env_bool(name: str, default: bool = False) -> bool:
    """Read a conventional boolean environment variable.

    Empty/unset values use ``default``. Invalid values fail fast so a typo does
    not silently enable an expensive model feature.
    """
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    value = raw.strip().lower()
    if value in {"1", "true", "yes", "on"}:
        return True
    if value in {"0", "false", "no", "off"}:
        return False
    raise ValueError(
        f"{name} must be one of: true/false, 1/0, yes/no, on/off (got {raw!r})"
    )


@dataclass(frozen=True)
class Settings:
    api_key: str
    data_root: Path = DATA_ROOT
    database_url: str = ""
    knowledge_provider: str = "none"
    knowledge_top_k: int = 8
    base_url: str = BEIJING_BASE_URL
    model: str = "qwen3.7-plus"
    # DashScope embedding model for guideline retrieval (OpenAI-compatible).
    embedding_model: str = "text-embedding-v3"
    embedding_dim: int = 1024
    # DashScope vision model for reading patient-uploaded lab report images/PDFs.
    vl_model: str = "qwen-vl-max"
    # Auth: HMAC secret for signing bearer tokens and token lifetime (seconds).
    auth_secret: str = ""
    auth_token_ttl: int = 43200  # 12h
    # Shared demo password for the seeded accounts (login screen shows a hint).
    seed_password: str = ""
    # Qwen 3.7 defaults to thinking, so explicitly disable it unless requested.
    enable_thinking: bool = False
    # Low temperature: this is a clinical-reasoning tool, we want stable output.
    temperature: float = 0.2
    request_timeout: float = 60.0
    # Guardrail so a runaway loop between the two agents cannot spin forever.
    max_inquiry_rounds: int = 8
    # Ask at least this many baseline questions before honoring an early stop, so
    # an asymptomatic/incidental presentation still gets a real history taken
    # instead of jumping straight to exams. Capped by max_inquiry_rounds.
    min_inquiry_rounds: int = 3
    # Hard cap on the exam-recommendation loop (§6.3) so it cannot keep ordering
    # exams the case does not have.
    max_exam_rounds: int = 3

    @property
    def configured(self) -> bool:
        return bool(self.api_key)

    @property
    def database_configured(self) -> bool:
        return bool(self.database_url)


def get_settings() -> Settings:
    return Settings(
        api_key=os.getenv("QWEN_API_KEY", "").strip(),
        base_url=os.getenv("QWEN_BASE_URL", BEIJING_BASE_URL).strip(),
        model=os.getenv("QWEN_MODEL", "qwen3.7-plus").strip(),
        enable_thinking=env_bool("QWEN_ENABLE_THINKING", False),
        database_url=os.getenv("DATABASE_URL", "").strip(),
        knowledge_provider=os.getenv("KNOWLEDGE_PROVIDER", "none").strip().lower(),
        knowledge_top_k=int(os.getenv("KNOWLEDGE_TOP_K", "8")),
        embedding_model=os.getenv("QWEN_EMBEDDING_MODEL", "text-embedding-v3").strip(),
        embedding_dim=int(os.getenv("QWEN_EMBEDDING_DIM", "1024")),
        vl_model=os.getenv("QWEN_VL_MODEL", "qwen-vl-max").strip(),
        auth_secret=os.getenv("AUTH_SECRET", "").strip(),
        auth_token_ttl=int(os.getenv("AUTH_TOKEN_TTL", "43200")),
        seed_password=os.getenv("SEED_PASSWORD", "").strip(),
    )


SETTINGS = get_settings()
