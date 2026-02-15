from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
from starlette.testclient import TestClient

from app.core.security import create_access_token
from app.database.session import get_db
from app.database.redis import get_redis
from app.users.models import User
from app.main import app


def _make_mock_user():
    user = MagicMock(spec=User)
    user.id = uuid4()
    user.email = "test@example.com"
    user.first_name = "Test"
    user.last_name = "User"
    user.created_at = "2026-01-01T00:00:00+00:00"
    user.updated_at = "2026-01-01T00:00:00+00:00"
    return user


@pytest.fixture
def mock_redis():
    redis = AsyncMock()
    redis.get.return_value = None
    pipe = MagicMock()
    pipe.incr = MagicMock()
    pipe.expire = MagicMock()
    pipe.execute = AsyncMock()
    redis.pipeline = MagicMock(return_value=pipe)
    return redis


@pytest.fixture
def client(mock_redis):
    """TestClient with DB and Redis overridden."""
    from httpx import ASGITransport, AsyncClient

    async def override_get_db():
        yield AsyncMock()

    async def override_get_redis():
        return mock_redis

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_redis] = override_get_redis
    yield
    app.dependency_overrides.clear()


class TestLoggingMiddleware:
    async def test_request_gets_request_id(self, client, mock_redis):
        from httpx import ASGITransport, AsyncClient

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            response = await ac.get("/health")

        assert response.status_code == 200
        assert "x-request-id" in response.headers

    async def test_logging_on_normal_request(self, client, mock_redis):
        from httpx import ASGITransport, AsyncClient

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            response = await ac.get("/health")

        assert response.status_code == 200


class TestRateLimitMiddleware:
    async def test_health_bypasses_rate_limit(self, client, mock_redis):
        from httpx import ASGITransport, AsyncClient

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            response = await ac.get("/health")

        assert response.status_code == 200
        # Redis should not be called for /health
        mock_redis.get.assert_not_called()

    async def test_docs_bypasses_rate_limit(self, client, mock_redis):
        from httpx import ASGITransport, AsyncClient

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            response = await ac.get("/docs")

        assert response.status_code == 200
        mock_redis.get.assert_not_called()

    async def test_rate_limit_applied_on_api_route(self, client, mock_redis):
        from httpx import ASGITransport, AsyncClient

        mock_redis.get.return_value = "1"

        with patch("app.middleware.rate_limit.get_redis", new_callable=AsyncMock, return_value=mock_redis):
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as ac:
                response = await ac.get("/api/users/profile")

        mock_redis.get.assert_called()

    async def test_rate_limit_exceeded(self, client, mock_redis):
        from httpx import ASGITransport, AsyncClient

        mock_redis.get.return_value = "999"

        with patch("app.middleware.rate_limit.get_redis", new_callable=AsyncMock, return_value=mock_redis):
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as ac:
                response = await ac.get("/api/users/profile")

        assert response.status_code == 429
        data = response.json()
        assert data["error"] == "RATE_LIMIT_EXCEEDED"

    async def test_rate_limit_redis_error_passes_through(self, client, mock_redis):
        from httpx import ASGITransport, AsyncClient

        with patch("app.middleware.rate_limit.get_redis", new_callable=AsyncMock, side_effect=Exception("Redis down")):
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as ac:
                response = await ac.get("/api/users/profile")

        # Should still get a response (rate limit is skipped on redis error)
        assert response.status_code in (403, 200, 401)
