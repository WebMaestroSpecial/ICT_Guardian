import os
from datetime import datetime, timedelta, timezone

import jwt
import pytest
import psycopg
from fastapi.testclient import TestClient

os.environ["SUPABASE_JWT_SECRET"] = "test-secret"

from app.main import app
from app.auth import AuthContext
from app.organisations import require_membership

client = TestClient(app)


def bearer(user_id: str) -> dict[str, str]:
    token = jwt.encode(
        {
            "sub": user_id,
            "aud": "authenticated",
            "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
        },
        "test-secret",
        algorithm="HS256",
    )
    return {"Authorization": f"Bearer {token}"}


def test_health_is_public() -> None:
    assert client.get("/health").status_code == 200


def test_ready_reports_database_unavailable(monkeypatch) -> None:
    def unavailable_connection():
        raise psycopg.OperationalError("database unavailable")

    monkeypatch.setattr("app.main.connect", unavailable_connection)
    response = client.get("/ready")
    assert response.status_code == 503


def test_protected_route_requires_token() -> None:
    assert client.get("/api/me").status_code == 401


def test_invalid_token_is_rejected() -> None:
    response = client.get(
        "/api/me",
        headers={"Authorization": "Bearer not-a-valid-token"},
    )
    assert response.status_code == 401
    assert response.json() == {"detail": "Authentication required"}


def test_token_without_subject_is_rejected() -> None:
    token = jwt.encode(
        {
            "aud": "authenticated",
            "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
        },
        "test-secret",
        algorithm="HS256",
    )
    response = client.get(
        "/api/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 401


def test_valid_token_resolves_user_without_database() -> None:
    response = client.get("/api/me", headers=bearer("11111111-1111-1111-1111-111111111111"))
    assert response.status_code == 200


class EmptyCursor:
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def execute(self, *args):
        return None

    def fetchone(self):
        return None


class EmptyConnection:
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def cursor(self):
        return EmptyCursor()


def test_cross_tenant_membership_returns_not_found(monkeypatch):
    monkeypatch.setattr("app.organisations.connect", lambda: EmptyConnection())
    auth = AuthContext(user_id="11111111-1111-1111-1111-111111111111")

    with pytest.raises(Exception) as error:
        require_membership("22222222-2222-2222-2222-222222222222", auth)

    assert getattr(error.value, "status_code", None) == 404
    assert getattr(error.value, "detail", None) == "Organisation not found"
