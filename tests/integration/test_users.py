import pytest
from httpx import AsyncClient

from app.users.models import User


@pytest.mark.asyncio
class TestUserRegistration:
    async def test_register_success(self, client: AsyncClient):
        response = await client.post(
            "/api/users/register",
            json={
                "email": "newuser@example.com",
                "password": "SecurePass123!",
                "first_name": "John",
                "last_name": "Doe",
            },
        )
        assert response.status_code == 201
        data = response.json()
        assert data["success"] is True
        assert data["data"]["email"] == "newuser@example.com"
        assert data["data"]["first_name"] == "John"
        assert "id" in data["data"]

    async def test_register_duplicate_email(self, client: AsyncClient, test_user: User):
        response = await client.post(
            "/api/users/register",
            json={
                "email": test_user.email,
                "password": "SecurePass123!",
                "first_name": "Another",
                "last_name": "User",
            },
        )
        assert response.status_code == 400

    async def test_register_invalid_email(self, client: AsyncClient):
        response = await client.post(
            "/api/users/register",
            json={
                "email": "not-an-email",
                "password": "SecurePass123!",
                "first_name": "John",
                "last_name": "Doe",
            },
        )
        assert response.status_code == 400

    async def test_register_short_password(self, client: AsyncClient):
        response = await client.post(
            "/api/users/register",
            json={
                "email": "test2@example.com",
                "password": "short",
                "first_name": "John",
                "last_name": "Doe",
            },
        )
        assert response.status_code == 400


@pytest.mark.asyncio
class TestUserLogin:
    async def test_login_success(self, client: AsyncClient, test_user: User):
        response = await client.post(
            "/api/users/login",
            json={"email": "testuser@example.com", "password": "TestPass123!"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "access_token" in data["data"]
        assert "refresh_token" in data["data"]
        assert data["data"]["token_type"] == "bearer"

    async def test_login_wrong_password(self, client: AsyncClient, test_user: User):
        response = await client.post(
            "/api/users/login",
            json={"email": "testuser@example.com", "password": "WrongPass123!"},
        )
        assert response.status_code == 401

    async def test_login_nonexistent_user(self, client: AsyncClient):
        response = await client.post(
            "/api/users/login",
            json={"email": "noone@example.com", "password": "TestPass123!"},
        )
        assert response.status_code == 401


@pytest.mark.asyncio
class TestUserProfile:
    async def test_get_profile(self, client: AsyncClient, auth_headers: dict):
        response = await client.get("/api/users/profile", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"]["email"] == "testuser@example.com"

    async def test_get_profile_unauthorized(self, client: AsyncClient):
        response = await client.get("/api/users/profile")
        assert response.status_code == 403

    async def test_update_profile(self, client: AsyncClient, auth_headers: dict):
        response = await client.put(
            "/api/users/profile",
            headers=auth_headers,
            json={"first_name": "Updated", "last_name": "Name"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["data"]["first_name"] == "Updated"
        assert data["data"]["last_name"] == "Name"


@pytest.mark.asyncio
class TestTokenRefresh:
    async def test_refresh_token_flow(self, client: AsyncClient, test_user: User):
        login_resp = await client.post(
            "/api/users/login",
            json={"email": "testuser@example.com", "password": "TestPass123!"},
        )
        refresh_token = login_resp.json()["data"]["refresh_token"]

        refresh_resp = await client.post(
            "/api/users/refresh",
            json={"refresh_token": refresh_token},
        )
        assert refresh_resp.status_code == 200
        data = refresh_resp.json()
        assert "access_token" in data["data"]

    async def test_refresh_invalid_token(self, client: AsyncClient):
        response = await client.post(
            "/api/users/refresh",
            json={"refresh_token": "invalid-token"},
        )
        assert response.status_code == 401
