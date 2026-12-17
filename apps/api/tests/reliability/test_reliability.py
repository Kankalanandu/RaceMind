"""
Phase 10 Reliability Tests — Deep Health Probes, Metrics Tracking, Input Validation, and Graceful Error Handling.
"""
from fastapi.testclient import TestClient


def test_deep_health_probe(client: TestClient):
    """Verify deep health check probes database connectivity and components."""
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "components" in data
    assert data["components"]["api"] == "healthy"
    assert data["components"]["database"] == "healthy"


def test_runtime_metrics_tracking(client: TestClient):
    """Verify runtime observability endpoint exports metrics."""
    # Issue requests
    client.get("/api/v1/health")
    client.get("/api/v1/health")

    response = client.get("/api/v1/metrics")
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
