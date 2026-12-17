"""
Phase 10 Security Tests — Authentication, Authorization, RBAC, Headers, CORS, and Secret Hygiene.
"""
import base64
import json
from datetime import datetime, timedelta, timezone

import jwt
from fastapi.testclient import TestClient
from racemind_config import settings

from src.core.security import create_access_token, get_password_hash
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

    disallowed = client.options(
        "/api/v1/auth/login",
        headers={
            "Origin": "https://evil.example.com",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert disallowed.headers.get("access-control-allow-origin") is None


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


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def test_jwt_valid_token_and_superuser_rbac(client: TestClient, db_session):
    """Valid HS256 JWT succeeds for authorized endpoints and preserves superuser RBAC."""
    admin = User(
        email="jwt_admin@racemind.ai",
        hashed_password=get_password_hash("AdminSecret123!"),
        is_active=True,
        is_superuser=True,
    )
    user = User(
        email="jwt_user@racemind.ai",
        hashed_password=get_password_hash("UserSecret123!"),
        is_active=True,
        is_superuser=False,
    )
    db_session.add_all([admin, user])
    db_session.commit()

    user_token = create_access_token(subject=user.email)
    admin_token = create_access_token(subject=admin.email)

    assert client.get("/api/v1/admin/overview", headers={"Authorization": f"Bearer {user_token}"}).status_code == 403
    assert client.get("/api/v1/admin/overview", headers={"Authorization": f"Bearer {admin_token}"}).status_code == 200


def test_jwt_wrong_secret_and_tampered_signature_rejected(client: TestClient, db_session):
    """Tokens signed with wrong key or modified payload must fail verification."""
    user = User(email="wrongsecret@racemind.ai", hashed_password="x", is_active=True, is_superuser=True)
    db_session.add(user)
    db_session.commit()

    wrong_tok = jwt.encode(
        {"sub": user.email, "exp": datetime.now(timezone.utc) + timedelta(minutes=15)},
        "completely-different-wrong-signing-secret-key-at-least-32b",
        algorithm="HS256",
    )
    assert client.get("/api/v1/admin/overview", headers={"Authorization": f"Bearer {wrong_tok}"}).status_code == 401

    valid_tok = create_access_token(subject=user.email)
    header, payload, sig = valid_tok.split(".")
    tampered = f"{header}.{payload}.{sig[:-2]}aa"
    assert client.get("/api/v1/admin/overview", headers={"Authorization": f"Bearer {tampered}"}).status_code == 401


def test_jwt_unsupported_algorithm_none_and_confusion_rejected(client: TestClient, db_session):
    """Untrusted JWT header algs (alg=none, alg=HS512, alg=RS256) cannot bypass verification."""
    user = User(email="algtest@racemind.ai", hashed_password="x", is_active=True, is_superuser=True)
    db_session.add(user)
    db_session.commit()

    exp_ts = int((datetime.now(timezone.utc) + timedelta(minutes=15)).timestamp())
    for forged_alg in ("none", "RS256"):
        h = _b64url(json.dumps({"alg": forged_alg, "typ": "JWT"}).encode())
        p = _b64url(json.dumps({"sub": user.email, "exp": exp_ts}).encode())
        forged = f"{h}.{p}."
        assert client.get("/api/v1/admin/overview", headers={"Authorization": f"Bearer {forged}"}).status_code == 401

    hs512_tok = jwt.encode({"sub": user.email, "exp": exp_ts}, settings.SECRET_KEY, algorithm="HS512")
    assert client.get("/api/v1/admin/overview", headers={"Authorization": f"Bearer {hs512_tok}"}).status_code == 401


def test_jwt_missing_required_claims_rejected(client: TestClient, db_session):
    """Tokens missing required 'sub' or 'exp' claims must be rejected."""
    user = User(email="claims@racemind.ai", hashed_password="x", is_active=True, is_superuser=True)
    db_session.add(user)
    db_session.commit()

    no_exp = jwt.encode({"sub": user.email}, settings.SECRET_KEY, algorithm="HS256")
    no_sub = jwt.encode({"exp": datetime.now(timezone.utc) + timedelta(minutes=15)}, settings.SECRET_KEY, algorithm="HS256")

    assert client.get("/api/v1/admin/overview", headers={"Authorization": f"Bearer {no_exp}"}).status_code == 401
    assert client.get("/api/v1/admin/overview", headers={"Authorization": f"Bearer {no_sub}"}).status_code == 401



def test_auth_rate_limiting_login_and_register(client: TestClient, db_session, monkeypatch):
    """Login and register allow normal requests up to limit and return 429 with Retry-After when exceeded."""
    from src.core.rate_limit import auth_rate_limiter

    monkeypatch.setattr(settings, "AUTH_RATE_LIMIT_LOGIN_REQUESTS", 3)
    monkeypatch.setattr(settings, "AUTH_RATE_LIMIT_REGISTER_REQUESTS", 2)
    monkeypatch.setattr(settings, "AUTH_RATE_LIMIT_WINDOW_SECONDS", 60)

    user = User(
        email="ratelimit@racemind.ai",
        hashed_password=get_password_hash("ValidPass123!"),
        is_active=True,
        is_superuser=False,
    )
    db_session.add(user)
    db_session.commit()

    auth_rate_limiter.reset()
    # 3 allowed login attempts
    for idx in range(3):
        res = client.post("/api/v1/auth/login", data={"username": "ratelimit@racemind.ai", "password": "ValidPass123!"})
        assert res.status_code == 200, f"Attempt {idx + 1} should succeed"

    # 4th attempt exceeds login limit -> HTTP 429 with Retry-After
    blocked = client.post("/api/v1/auth/login", data={"username": "ratelimit@racemind.ai", "password": "ValidPass123!"})
    assert blocked.status_code == 429
    assert int(blocked.headers.get("Retry-After", "0")) >= 1

    # Simulated process restart clears in-memory state cleanly (documented single-worker behavior)
    auth_rate_limiter.reset()
    after_restart = client.post("/api/v1/auth/login", data={"username": "ratelimit@racemind.ai", "password": "ValidPass123!"})
    assert after_restart.status_code == 200

    # Registration has independent bucket limit (2 allowed, 3rd returns 429)
    for idx in range(2):
        r = client.post(
            "/api/v1/auth/register",
            json={"email": f"rl_reg_{idx}@racemind.ai", "password": "ValidPassword!123", "full_name": "RL User"},
        )
        assert r.status_code == 200

    blocked_reg = client.post(
        "/api/v1/auth/register",
        json={"email": "rl_reg_2@racemind.ai", "password": "ValidPassword!123", "full_name": "RL User"},
    )
    assert blocked_reg.status_code == 429
    assert int(blocked_reg.headers.get("Retry-After", "0")) >= 1


def test_metrics_endpoints_rbac_protection(client: TestClient, db_session):
    """Operational metrics endpoints reject anonymous (401) and non-admin (403) callers cleanly."""
    admin = User(email="sec_admin_m@racemind.ai", hashed_password="x", is_active=True, is_superuser=True)
    regular = User(email="sec_user_m@racemind.ai", hashed_password="x", is_active=True, is_superuser=False)
    db_session.add_all([admin, regular])
    db_session.commit()

    user_hdrs = {"Authorization": f"Bearer {create_access_token(subject=regular.email)}"}
    admin_hdrs = {"Authorization": f"Bearer {create_access_token(subject=admin.email)}"}

    for path in ("/api/v1/metrics", "/api/v1/live/ws-metrics"):
        assert client.get(path).status_code == 401
        assert client.get(path, headers=user_hdrs).status_code == 403
        assert client.get(path, headers=admin_hdrs).status_code == 200


def test_database_url_portability_and_remote_ssl_enforcement():
    """Remote PostgreSQL DSNs enforce sslmode=require while local Postgres remains usable without SSL."""
    import pytest
    from racemind_config.settings import AppSettings, normalize_postgres_url

    local_url = normalize_postgres_url("postgres://user:pass@localhost:5432/racemind_db")
    assert local_url.startswith("postgresql+psycopg2://")
    assert "sslmode=" not in local_url

    neon_url = normalize_postgres_url("postgres://user:secretpw@ep-demo-pooler.ap-southeast-1.aws.neon.tech/neondb")
    assert neon_url.startswith("postgresql+psycopg2://")
    assert "sslmode=require" in neon_url

    with pytest.raises(ValueError) as exc_info:
        normalize_postgres_url("postgresql://user:supersecretpw123@ep-demo.aws.neon.tech/neondb?sslmode=disable")
    assert "supersecretpw123" not in str(exc_info.value)

    cfg = AppSettings(
        ENVIRONMENT="production",
        SECRET_KEY="a" * 40,
        DATABASE_URL="postgresql://u:p@ep-pooler.aws.neon.tech/neondb",
        DIRECT_DATABASE_URL="postgresql://u:p@ep-direct.aws.neon.tech/neondb",
    )
    assert "ep-pooler" in cfg.database_url and "sslmode=require" in cfg.database_url
    assert "ep-direct" in cfg.alembic_database_url and "sslmode=require" in cfg.alembic_database_url
