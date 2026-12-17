from fastapi.testclient import TestClient

from src.models.core import Circuit


def test_get_circuits_list(client: TestClient, db_session):
    # Ensure at least one circuit exists
    c = db_session.query(Circuit).first()
    if not c:
        c = Circuit(name="Silverstone Circuit", location="Silverstone", country="United Kingdom", length_meters=5891, source="demo")
        db_session.add(c)
        db_session.commit()

    response = client.get("/api/v1/events/circuits")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1
    assert any(item["name"] == c.name for item in data)


def test_get_circuit_profile_with_analytics(client: TestClient, db_session):
    c = db_session.query(Circuit).first()
    if not c:
        c = Circuit(name="Monza Circuit", location="Monza", country="Italy", length_meters=5793, source="demo")
        db_session.add(c)
        db_session.commit()

    response = client.get(f"/api/v1/events/circuits/{c.id}")
    assert response.status_code == 200
    data = response.json()

    # Verify observed core fields
    assert data["id"] == c.id
    assert data["name"] == c.name
    assert data["country"] == c.country
    assert data["length_meters"] == c.length_meters

    # Invariant check: unrecorded physical fields are strictly null, not fabricated
    assert data["turns"] is None
    assert data["drs_zones"] is None
    assert data["elevation"] is None

    # Verify derived analytics structure
    assert "analytics" in data
    analytics = data["analytics"]
    assert "total_laps_recorded" in analytics
    assert "pit_stops_count" in analytics
    assert "tyre_compounds" in analytics
    assert isinstance(data["races"], list)


def test_get_nonexistent_circuit(client: TestClient):
    response = client.get("/api/v1/events/circuits/999999")
    assert response.status_code == 404
    assert response.json()["detail"] == "Circuit not found"
