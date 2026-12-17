from fastapi.testclient import TestClient

from src.models.user import User


def test_admin_trigger_ingestion(client: TestClient, db_session):
    # Register and get token with admin superuser privilege
    user_data = {
        "email": "ingest_admin@racemind.ai",
        "password": "pass"
    }
    client.post("/api/v1/auth/register", json=user_data)
    user = db_session.query(User).filter(User.email == "ingest_admin@racemind.ai").first()
    if user:
        user.is_superuser = True
        db_session.commit()
    login_resp = client.post("/api/v1/auth/login", data={"username": "ingest_admin@racemind.ai", "password": "pass"})
    token = login_resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Trigger demo ingestion
    response = client.post("/api/v1/admin/ingest/drivers/demo", headers=headers)
    assert response.status_code == 200
    assert response.json() == {"message": "Ingestion job scheduled for provider demo"}

    # Invalid provider
    response_invalid = client.post("/api/v1/admin/ingest/drivers/fake", headers=headers)
    assert response_invalid.status_code == 400
