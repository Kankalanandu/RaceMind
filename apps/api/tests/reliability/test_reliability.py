"""
Phase 10 Reliability Tests — Deep Health Probes, Metrics Tracking, Input Validation, and Graceful Error Handling.
"""
from fastapi.testclient import TestClient

from src.core.security import create_access_token
from src.models.user import User


def test_deep_health_probe(client: TestClient):
    """Verify deep health check probes database connectivity and components."""
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "components" in data
    assert data["components"]["api"] == "healthy"
    assert data["components"]["database"] == "healthy"


def test_runtime_metrics_tracking(client: TestClient, db_session):
    """Verify runtime observability endpoint requires superuser auth and exports metrics."""
    assert client.get("/api/v1/metrics").status_code == 401

    admin = User(
        email="metrics_admin@racemind.ai",
        hashed_password="hashed_dummy_password",
        is_active=True,
        is_superuser=True,
    )
    db_session.add(admin)
    db_session.commit()
    token = create_access_token(subject=admin.email)

    # Issue requests
    client.get("/api/v1/health")
    client.get("/api/v1/health")

    response = client.get("/api/v1/metrics", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    data = response.json()
    assert data["total_requests"] >= 2
    assert "uptime_seconds" in data
    assert "api_version" in data


def test_malformed_input_validation_rejection(client: TestClient):
    """Verify Pydantic request validation returns HTTP 422 instead of unhandled 500."""
    malformed_payload = {
        "email": "not-an-email",
        # missing password field
    }
    response = client.post("/api/v1/auth/register", json=malformed_payload)
    assert response.status_code == 422
    assert "detail" in response.json()


def test_nonexistent_entity_graceful_404(client: TestClient):
    """Querying non-existent entities returns clean HTTP 404."""
    response = client.get("/api/v1/simulations/scenarios/999999")
    assert response.status_code == 404
    assert "not found" in response.json().get("detail", "").lower()

    pred_response = client.get("/api/v1/predictions/sessions/999999")
    assert pred_response.status_code == 404
