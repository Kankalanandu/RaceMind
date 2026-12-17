from fastapi.testclient import TestClient

from src.models.user import User


def test_admin_unauthenticated_forbidden(client: TestClient):
    """Unauthenticated requests to admin endpoints must return 401 Unauthorized."""
    resp = client.get("/api/v1/admin/overview")
    assert resp.status_code == 401


def test_admin_non_superuser_forbidden(client: TestClient, db_session):
    """
    Standard authenticated users without is_superuser privileges
    MUST receive 403 Forbidden on all administrative endpoints.
    """
    # 1. Register normal user (defaults to is_superuser=False)
    user_data = {"email": "regular_user@racemind.ai", "password": "password123"}
    client.post("/api/v1/auth/register", json=user_data)
    login_resp = client.post(
        "/api/v1/auth/login",
        data={"username": "regular_user@racemind.ai", "password": "password123"},
    )
    assert login_resp.status_code == 200
    token = login_resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 2. Attempt to access admin overview
    resp_overview = client.get("/api/v1/admin/overview", headers=headers)
    assert resp_overview.status_code == 403
    assert "administrative privileges" in resp_overview.json()["detail"].lower()

    # 3. Attempt to access admin audit logs
    resp_logs = client.get("/api/v1/admin/audit-logs", headers=headers)
    assert resp_logs.status_code == 403

    # 4. Attempt to trigger ingestion
    resp_trigger = client.post("/api/v1/admin/ingest/drivers/demo", headers=headers)
    assert resp_trigger.status_code == 403


def test_admin_superuser_authorized(client: TestClient, db_session):
    """
    Superuser authenticated users are permitted access to overview, audit logs,
    and ingestion triggers.
    """
    user_data = {"email": "root_admin@racemind.ai", "password": "password123"}
    client.post("/api/v1/auth/register", json=user_data)
    user = db_session.query(User).filter(User.email == "root_admin@racemind.ai").first()
    assert user is not None
    user.is_superuser = True
    db_session.commit()

    login_resp = client.post(
        "/api/v1/auth/login",
        data={"username": "root_admin@racemind.ai", "password": "password123"},
    )
    token = login_resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 1. Access Overview
    resp_overview = client.get("/api/v1/admin/overview", headers=headers)
    assert resp_overview.status_code == 200
    data = resp_overview.json()
    assert data["system_health"] == "HEALTHY"
    assert data["database_status"] == "CONNECTED"
    assert "coverage_ledger" in data
    assert "jobs_summary" in data

    # 2. Access Audit Logs
    resp_logs = client.get("/api/v1/admin/audit-logs", headers=headers)
    assert resp_logs.status_code == 200
    assert isinstance(resp_logs.json(), list)

    # 3. Access Status
    resp_status = client.get("/api/v1/admin/status", headers=headers)
    assert resp_status.status_code == 200

    # 4. Access Sources
    resp_sources = client.get("/api/v1/admin/sources", headers=headers)
    assert resp_sources.status_code == 200
