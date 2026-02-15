from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient

from app.core.security import create_access_token
from app.database.session import get_db
from app.database.redis import get_redis
from app.core.dependencies import get_current_user
from app.items.models import Item
from app.items.schemas import PaginatedItemsResponse, PaginationMeta, CategoryDensityResponse
from app.users.models import User
from app.main import app
from app.users.router import _get_service as users_get_service
from app.items.router import _get_service as items_get_service


def _mock_user():
    user = MagicMock(spec=User)
    user.id = uuid4()
    user.email = "router@test.com"
    user.first_name = "Router"
    user.last_name = "Test"
    user.created_at = "2026-01-01T00:00:00+00:00"
    user.updated_at = "2026-01-01T00:00:00+00:00"
    return user


def _mock_item(user_id=None):
    item = MagicMock(spec=Item)
    item.id = uuid4()
    item.name = "Test Item"
    item.category = "electronics"
    item.status = "active"
    item.user_id = user_id or uuid4()
    item.created_at = "2026-01-01T00:00:00+00:00"
    item.updated_at = "2026-01-01T00:00:00+00:00"
    return item


@pytest.fixture
def mock_user():
    return _mock_user()


@pytest.fixture
def mock_user_svc():
    return AsyncMock()


@pytest.fixture
def mock_item_svc():
    return AsyncMock()


@pytest.fixture
def setup_app(mock_user, mock_user_svc, mock_item_svc):
    mock_redis = AsyncMock()
    mock_redis.get.return_value = None
    mock_redis.pipeline.return_value = AsyncMock()

    async def override_get_db():
        yield AsyncMock()

    async def override_get_redis():
        return mock_redis

    async def override_current_user():
        return mock_user

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_redis] = override_get_redis
    app.dependency_overrides[get_current_user] = override_current_user
    app.dependency_overrides[users_get_service] = lambda: mock_user_svc
    app.dependency_overrides[items_get_service] = lambda: mock_item_svc
    yield
    app.dependency_overrides.clear()


class TestUserRoutes:
    async def test_register(self, setup_app, mock_user_svc, mock_user):
        mock_user_svc.register.return_value = mock_user

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            response = await ac.post("/api/users/register", json={
                "email": "new@test.com",
                "password": "SecurePass123!",
                "first_name": "New",
                "last_name": "User",
            })

        assert response.status_code == 201
        assert response.json()["success"] is True

    async def test_login(self, setup_app, mock_user_svc):
        mock_user_svc.login.return_value = {
            "access_token": "tok",
            "refresh_token": "ref",
            "token_type": "bearer",
            "expires_in": 3600,
        }

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            response = await ac.post("/api/users/login", json={
                "email": "test@test.com",
                "password": "SecurePass123!",
            })

        assert response.status_code == 200
        assert response.json()["data"]["access_token"] == "tok"

    async def test_refresh(self, setup_app, mock_user_svc):
        mock_user_svc.refresh_token.return_value = {
            "access_token": "newtok",
            "token_type": "bearer",
            "expires_in": 3600,
        }

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            response = await ac.post("/api/users/refresh", json={"refresh_token": "sometoken"})

        assert response.status_code == 200
        assert response.json()["data"]["access_token"] == "newtok"

    async def test_get_profile(self, setup_app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            response = await ac.get("/api/users/profile")

        assert response.status_code == 200
        assert response.json()["success"] is True

    async def test_update_profile(self, setup_app, mock_user_svc, mock_user):
        mock_user.first_name = "Updated"
        mock_user_svc.update_profile.return_value = mock_user

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            response = await ac.put("/api/users/profile", json={"first_name": "Updated"})

        assert response.status_code == 200


class TestItemRoutes:
    async def test_create_item(self, setup_app, mock_item_svc, mock_user):
        item = _mock_item(user_id=mock_user.id)
        mock_item_svc.create_item.return_value = item

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            response = await ac.post("/api/items", json={
                "name": "Laptop",
                "category": "electronics",
                "status": "active",
            })

        assert response.status_code == 201
        assert response.json()["success"] is True

    async def test_get_item(self, setup_app, mock_item_svc):
        item = _mock_item()
        mock_item_svc.get_item.return_value = item

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            response = await ac.get(f"/api/items/{item.id}")

        assert response.status_code == 200

    async def test_update_item(self, setup_app, mock_item_svc):
        item = _mock_item()
        mock_item_svc.update_item.return_value = item

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            response = await ac.put(f"/api/items/{item.id}", json={"name": "Updated"})

        assert response.status_code == 200

    async def test_delete_item(self, setup_app, mock_item_svc):
        mock_item_svc.delete_item.return_value = None

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            response = await ac.delete(f"/api/items/{uuid4()}")

        assert response.status_code == 204

    async def test_list_items(self, setup_app, mock_item_svc):
        mock_item_svc.list_items.return_value = PaginatedItemsResponse(
            items=[],
            pagination=PaginationMeta(page=1, per_page=10, total_items=0, total_pages=0),
        )

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            response = await ac.get("/api/items")

        assert response.status_code == 200
        assert response.json()["success"] is True

    async def test_category_density(self, setup_app, mock_item_svc):
        mock_item_svc.get_category_density.return_value = CategoryDensityResponse(
            total_items=0, categories=[]
        )

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            response = await ac.get("/api/items/analytics/category-density")

        assert response.status_code == 200


class TestExceptionHandlers:
    async def test_validation_error(self, setup_app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            response = await ac.post("/api/users/register", json={})

        assert response.status_code == 400
        data = response.json()
        assert data["success"] is False
        assert data["error"] == "VALIDATION_ERROR"

    async def test_health_endpoint(self, setup_app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            response = await ac.get("/health")

        assert response.status_code == 200
        assert response.json()["status"] == "healthy"
