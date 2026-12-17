from fastapi.testclient import TestClient


def test_register_and_login(client: TestClient):
    # Register user
    user_data = {
        "email": "test@racemind.ai",
        "password": "securepassword123",
        "full_name": "Test User"
    }
    response = client.post("/api/v1/auth/register", json=user_data)
    assert response.status_code == 200
    assert response.json()["email"] == "test@racemind.ai"
    assert "password" not in response.json()
    assert "hashed_password" not in response.json()

    # Login user
    login_data = {
        "username": "test@racemind.ai",
        "password": "securepassword123"
    }
    response = client.post("/api/v1/auth/login", data=login_data)
    assert response.status_code == 200
    token_data = response.json()
    assert "access_token" in token_data
    assert token_data["token_type"] == "bearer"
    
    # Test protected /me endpoint
    headers = {"Authorization": f"Bearer {token_data['access_token']}"}
    response = client.get("/api/v1/users/me", headers=headers)
    assert response.status_code == 200
    assert response.json()["email"] == "test@racemind.ai"
