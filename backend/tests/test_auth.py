"""Auth: password hashing, signed tokens, and the login/records endpoints.

Security primitives are pure stdlib (no DB). Endpoint tests monkeypatch the DB
seam and account service so they run without PostgreSQL."""
from fastapi.testclient import TestClient
from types import SimpleNamespace

from app.api import server
from app.auth import security


def test_password_hash_roundtrip():
    stored = security.hash_password("unit-test-password")
    assert stored.startswith("pbkdf2_sha256$")
    assert security.verify_password("unit-test-password", stored)
    assert not security.verify_password("wrong", stored)


def test_password_verify_rejects_garbage():
    assert not security.verify_password("x", "not-a-valid-hash")
    assert not security.verify_password("x", "")


def test_token_roundtrip_and_fields(monkeypatch):
    monkeypatch.setattr(security, "SETTINGS", SimpleNamespace(auth_secret="unit-test-only-secret"))
    token = security.create_token("d1", "doctor")
    payload = security.verify_token(token)
    assert payload["user_id"] == "d1"
    assert payload["role"] == "doctor"


def test_token_rejects_expired(monkeypatch):
    monkeypatch.setattr(security, "SETTINGS", SimpleNamespace(auth_secret="unit-test-only-secret"))
    token = security.create_token("d1", "doctor", ttl=-1)
    assert security.verify_token(token) is None


def test_token_rejects_tampering(monkeypatch):
    monkeypatch.setattr(security, "SETTINGS", SimpleNamespace(auth_secret="unit-test-only-secret"))
    token = security.create_token("d1", "doctor")
    body, sig = token.split(".", 1)
    assert security.verify_token(f"{body}x.{sig}") is None  # mutated payload
    assert security.verify_token("garbage") is None


def test_login_requires_database(monkeypatch):
    monkeypatch.setattr(server, "database_configured", lambda: False)
    r = TestClient(server.app).post("/api/auth/login", json={"username": "li", "password": "x"})
    assert r.status_code == 503


def test_login_success_and_bad_credentials(monkeypatch):
    monkeypatch.setattr(server, "database_configured", lambda: True)

    def _auth(username, password):
        if username == "li" and password == "unit-test-password":
            return {"token": "tok-123", "user": {"user_id": "d1", "role": "doctor",
                                                 "display_name": "李医生"}}
        return None

    monkeypatch.setattr(server, "authenticate", _auth)
    client = TestClient(server.app)

    ok = client.post("/api/auth/login", json={"username": "li", "password": "unit-test-password"})
    assert ok.status_code == 200
    assert ok.json()["token"] == "tok-123"
    assert ok.json()["user"]["role"] == "doctor"

    bad = client.post("/api/auth/login", json={"username": "li", "password": "nope"})
    assert bad.status_code == 401


def test_me_requires_token():
    assert TestClient(server.app).get("/api/auth/me").status_code == 401


def test_me_returns_user_for_valid_token(monkeypatch):
    monkeypatch.setattr(server, "user_from_token",
                        lambda tok: {"user_id": "d1", "role": "doctor"} if tok == "good" else None)
    r = TestClient(server.app).get("/api/auth/me", headers={"Authorization": "Bearer good"})
    assert r.status_code == 200
    assert r.json()["user"]["user_id"] == "d1"


def test_records_requires_auth():
    assert TestClient(server.app).get("/api/records/consultations").status_code == 401


def test_records_scopes_by_role(monkeypatch):
    monkeypatch.setattr(server, "database_configured", lambda: True)
    monkeypatch.setattr(server, "user_from_token",
                        lambda tok: {"user_id": "d1", "role": "doctor", "patient_id": None})
    captured = {}

    def _list(*, role, user_id, patient_id, limit=200):
        captured.update(role=role, user_id=user_id, patient_id=patient_id)
        return [{"session_id": "s1", "case_id": "C1", "primary_diagnosis": "胰腺癌"}]

    monkeypatch.setattr(server, "list_consultation_records", _list)
    r = TestClient(server.app).get("/api/records/consultations",
                                   headers={"Authorization": "Bearer good"})
    assert r.status_code == 200
    assert r.json()["count"] == 1
    assert captured == {"role": "doctor", "user_id": "d1", "patient_id": ""}
