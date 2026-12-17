from fastapi.testclient import TestClient


def test_driver_crud(client: TestClient):
    # Register and get token
    user_data = {
        "email": "driver_admin@racemind.ai",
        "password": "pass"
    }
    client.post("/api/v1/auth/register", json=user_data)
    login_resp = client.post("/api/v1/auth/login", data={"username": "driver_admin@racemind.ai", "password": "pass"})
    token = login_resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Create a driver
    driver_data = {
        "code": "ALO",
        "first_name": "Fernando",
        "last_name": "Alonso",
        "source": "manual"
    }
    response = client.post("/api/v1/drivers/", json=driver_data, headers=headers)
    assert response.status_code == 200, response.text
    created_driver = response.json()
    assert created_driver["code"] == "ALO"
    driver_id = created_driver["id"]

    # Try creating without auth
    response = client.post("/api/v1/drivers/", json=driver_data)
    assert response.status_code == 401

    # Get driver by ID
    response = client.get(f"/api/v1/drivers/{driver_id}")
    assert response.status_code == 200
    assert response.json()["code"] == "ALO"

    # Get list of drivers (pagination)
    response = client.get("/api/v1/drivers/?skip=0&limit=10")
    assert response.status_code == 200
    assert len(response.json()) >= 1
