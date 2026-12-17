"""
Phase 10 Security Tests — Authentication, Authorization, RBAC, Headers, CORS, and Secret Hygiene.
"""
from datetime import timedelta

from fastapi.testclient import TestClient
from racemind_config import settings

from src.core.security import create_access_token
from src.models.user import User


def test_secret_key_cryptographic_strength():
    """Verify SECRET_KEY complies with RFC 7518 recommendation of >= 32 bytes."""
    assert len(settings.SECRET_KEY.encode("utf-8")) >= 32


def test_security_headers_present(client: TestClient):
    """Verify HTTP response headers enforce browser security protections."""
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.headers.get("X-Content-Type-Options") == "nosniff"
    assert response.headers.get("X-Frame-Options") == "DENY"
    assert "1; mode=block" in response.headers.get("X-XSS-Protection", "")
    assert "strict-origin" in response.headers.get("Referrer-Policy", "")


def test_cors_preflight_headers(client: TestClient):
    """Verify CORS preflight handling allows permitted frontend origins."""
    headers = {
        "Origin": "http://localhost:5173",
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "authorization,content-type",
    }
    response = client.options("/api/v1/auth/login", headers=headers)
    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://localhost:5173"
    assert "POST" in response.headers.get("access-control-allow-methods", "")


def test_unauthenticated_request_rejected(client: TestClient):
    """Endpoints requiring authentication must reject unauthenticated requests."""
    response = client.post("/api/v1/admin/ingest/drivers/demo")
    assert response.status_code == 401


def test_invalid_jwt_token_rejected(client: TestClient):
    """Malformed or tampered tokens must be rejected."""
    headers = {"Authorization": "Bearer invalid.fake.token"}
    response = client.post("/api/v1/admin/ingest/drivers/demo", headers=headers)
    assert response.status_code == 401


def test_expired_jwt_token_rejected(client: TestClient, db_session):
    """Tokens past expiration must be rejected."""
    user = User(
        email="expired_user@racemind.ai",
        hashed_password="hashed_dummy_password",
        is_active=True,
    )
    db_session.add(user)
    db_session.commit()

    expired_token = create_access_token(
        subject=user.email,
        expires_delta=timedelta(seconds=-60)  # expired 1 minute ago
    )
    headers = {"Authorization": f"Bearer {expired_token}"}
    response = client.post("/api/v1/admin/ingest/drivers/demo", headers=headers)
    assert response.status_code == 401


def test_inactive_user_rbac_rejection(client: TestClient, db_session):
    """Inactive users must be blocked from executing actions."""
    inactive_user = User(
        email="inactive@racemind.ai",
        hashed_password="hashed_dummy_password",
        is_active=False,
    )
    db_session.add(inactive_user)
    db_session.commit()

    token = create_access_token(subject=inactive_user.email)
    headers = {"Authorization": f"Bearer {token}"}

    response = client.post("/api/v1/admin/ingest/drivers/demo", headers=headers)
    assert response.status_code == 403
    assert "Inactive user" in response.json().get("detail", "")
