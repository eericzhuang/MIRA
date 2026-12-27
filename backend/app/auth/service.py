"""Account service: authentication, token resolution, and demo-account seeding.

All functions no-op safely when the database is not configured (login simply
fails), so the rest of the app keeps working file-only.
"""
from __future__ import annotations

from ..config import SETTINGS
from ..db import repository as repo
from ..db.database import configured
from .security import create_token, hash_password, verify_password, verify_token

_PUBLIC_FIELDS = ("user_id", "username", "role", "display_name", "title",
                  "department", "patient_id")


def public_user(user: dict) -> dict:
    """Drop the password hash before a user object leaves the server."""
    return {key: user.get(key) for key in _PUBLIC_FIELDS}


def authenticate(username: str, password: str) -> dict | None:
    """Return ``{"token", "user"}`` on success, else None."""
    if not configured():
        return None
    user = repo.get_user_by_username(username.strip())
    if not user or not user.get("active"):
        return None
    if not verify_password(password, user.get("password_hash", "")):
        return None
    token = create_token(user["user_id"], user["role"])
    return {"token": token, "user": public_user(user)}


def user_from_token(token: str) -> dict | None:
    """Resolve a bearer token to the current public user, or None."""
    payload = verify_token(token) if token else None
    if not payload or not configured():
        return None
    user = repo.get_user_by_id(payload["user_id"])
    if not user or not user.get("active"):
        return None
    return public_user(user)


# Demo staff mirror the frontend DOCTORS list so identities line up.
_SEED_DOCTORS = [
    ("d1", "li", "李医生", "主治医师", "肝胆外科"),
    ("d2", "wang", "王医生", "副主任医师", "消化内科"),
    ("d3", "zhang", "张医生", "主任医师", "肿瘤内科"),
    ("d4", "chen", "陈医生", "主治医师", "内分泌科"),
]


def seed_default_users() -> int:
    """Idempotently create demo accounts when the table is empty. Returns count."""
    if not configured() or repo.count_users() > 0:
        return 0
    # Never create accounts with a built-in or empty shared password.
    if not SETTINGS.seed_password:
        return 0
    shared = hash_password(SETTINGS.seed_password)
    created = 0
    for user_id, username, name, title, dept in _SEED_DOCTORS:
        repo.upsert_user(user_id=user_id, username=username, password_hash=shared,
                         role="doctor", display_name=name, title=title, department=dept)
        created += 1
    repo.upsert_user(user_id="admin", username="admin", password_hash=shared,
                     role="admin", display_name="系统管理员", title="平台管理员")
    created += 1
    # One patient portal account per known case, linked by case id.
    from ..data.store import list_case_ids
    for index, case_id in enumerate(list_case_ids(), 1):
        repo.upsert_user(user_id=f"patient-{case_id}", username=f"patient{index}",
                         password_hash=shared, role="patient",
                         display_name=f"患者{index}", patient_id=case_id)
        created += 1
    return created
