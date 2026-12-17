import pytest
from fastapi.testclient import TestClient

from src.models.core import Constructor, Driver


@pytest.fixture
def auth_headers(client: TestClient, db_session):
    user_data = {"email": "researcher@racemind.ai", "password": "password123"}
    client.post("/api/v1/auth/register", json=user_data)
    login_resp = client.post(
        "/api/v1/auth/login",
        data={"username": "researcher@racemind.ai", "password": "password123"},
    )
    token = login_resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_research_catalog(client: TestClient, auth_headers):
    resp = client.get("/api/v1/research/catalog", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert "dimensions" in data
    assert "metrics" in data
    assert "group_by_options" in data
    assert data["sql_execution_allowed"] is False


def test_research_provenance(client: TestClient, auth_headers):
    resp = client.get("/api/v1/research/provenance", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["data_source"] == "canonical_authoritative_database"
    assert data["data_quality_status"] == "VERIFIED"


def test_controlled_driver_metric_query(client: TestClient, auth_headers, db_session):
    # Ensure a driver exists
    d = db_session.query(Driver).first()
    if not d:
        d = Driver(code="HAM", first_name="Lewis", last_name="Hamilton", source="demo")
        db_session.add(d)
        db_session.commit()

    payload = {
        "dimension": "driver",
        "metric": "points",
        "group_by": "none",
    }
    resp = client.post("/api/v1/research/query", json=payload, headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert "provenance" in data
    assert "results" in data
    assert data["provenance"]["dimension"] == "driver"
    assert data["provenance"]["metric"] == "points"
    assert isinstance(data["results"], list)


def test_controlled_constructor_metric_query(client: TestClient, auth_headers, db_session):
    c = db_session.query(Constructor).first()
    if not c:
        c = Constructor(name="McLaren", source="demo")
        db_session.add(c)
        db_session.commit()

    payload = {
        "dimension": "constructor",
        "metric": "points",
    }
    resp = client.post("/api/v1/research/query", json=payload, headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["provenance"]["dimension"] == "constructor"
    assert isinstance(data["results"], list)


def test_query_security_rejects_sql_injection(client: TestClient, auth_headers):
    """
    Verify that arbitrary SQL injection or non-whitelisted dimensions/metrics
    are strictly rejected by validation with HTTP 422.
    """
    # 1. SQL Injection attempt in dimension
    sql_payload = {
        "dimension": "driver; DROP TABLE users; --",
        "metric": "points",
    }
    resp = client.post("/api/v1/research/query", json=sql_payload, headers=auth_headers)
    assert resp.status_code == 422

    # 2. Arbitrary non-catalog metric
    bad_metric = {
        "dimension": "driver",
        "metric": "SELECT * FROM users",
    }
    resp_metric = client.post("/api/v1/research/query", json=bad_metric, headers=auth_headers)
    assert resp_metric.status_code == 422


def test_entity_comparison_driver(client: TestClient, auth_headers, db_session):
    drivers = db_session.query(Driver).limit(2).all()
    if len(drivers) < 2:
        d1 = Driver(code="VER", first_name="Max", last_name="Verstappen", source="demo")
        d2 = Driver(code="NOR", first_name="Lando", last_name="Norris", source="demo")
        db_session.add_all([d1, d2])
        db_session.commit()
        drivers = [d1, d2]

    payload = {
        "entity_type": "driver",
        "entity_id_1": drivers[0].id,
        "entity_id_2": drivers[1].id,
    }
    resp = client.post("/api/v1/research/compare", json=payload, headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["entity_type"] == "driver"
    assert "entity_1" in data
    assert "entity_2" in data
    assert "metrics" in data
    assert len(data["metrics"]) > 0
    assert any(m["metric_name"] == "points" for m in data["metrics"])
