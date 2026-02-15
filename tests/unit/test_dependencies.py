from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from jose import JWTError

from app.core.dependencies import get_current_user
from app.core.security import create_access_token
from app.users.models import User


class TestGetCurrentUser:
    async def test_valid_token_returns_user(self):
        user_id = uuid4()
        token = create_access_token(user_id)
        credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)

        mock_db = AsyncMock()
        mock_user = MagicMock(spec=User)
        mock_user.id = user_id

        with patch("app.core.dependencies.UserRepository") as MockRepo:
            repo_instance = AsyncMock()
            repo_instance.get_by_id.return_value = mock_user
            MockRepo.return_value = repo_instance

            result = await get_current_user(credentials=credentials, db=mock_db)

        assert result == mock_user
        repo_instance.get_by_id.assert_awaited_once_with(user_id)

    async def test_invalid_token_raises_401(self):
        credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials="invalid.token.here")
        mock_db = AsyncMock()

        with pytest.raises(HTTPException) as exc_info:
            await get_current_user(credentials=credentials, db=mock_db)

        assert exc_info.value.status_code == 401

    async def test_user_not_found_raises_401(self):
        user_id = uuid4()
        token = create_access_token(user_id)
        credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)

        mock_db = AsyncMock()

        with patch("app.core.dependencies.UserRepository") as MockRepo:
            repo_instance = AsyncMock()
            repo_instance.get_by_id.return_value = None
            MockRepo.return_value = repo_instance

            with pytest.raises(HTTPException) as exc_info:
                await get_current_user(credentials=credentials, db=mock_db)

        assert exc_info.value.status_code == 401


class TestConfig:
    def test_settings_loads(self):
        from app.core.config import get_settings

        settings = get_settings()
        assert settings.API_PREFIX == "/api"
        assert settings.JWT_ALGORITHM == "HS256"
        assert settings.ACCESS_TOKEN_EXPIRE_MINUTES > 0

    def test_settings_cached(self):
        from app.core.config import get_settings

        s1 = get_settings()
        s2 = get_settings()
        assert s1 is s2


class TestRedisModule:
    async def test_get_redis_creates_client(self):
        import app.database.redis as redis_mod

        original = redis_mod.redis_client
        redis_mod.redis_client = None

        with patch("app.database.redis.from_url") as mock_from_url:
            mock_client = AsyncMock()
            mock_from_url.return_value = mock_client

            result = await redis_mod.get_redis()

            assert result == mock_client
            mock_from_url.assert_called_once()

        redis_mod.redis_client = original

    async def test_get_redis_returns_existing(self):
        import app.database.redis as redis_mod

        original = redis_mod.redis_client
        mock_client = AsyncMock()
        redis_mod.redis_client = mock_client

        result = await redis_mod.get_redis()
        assert result == mock_client

        redis_mod.redis_client = original

    async def test_close_redis(self):
        import app.database.redis as redis_mod

        original = redis_mod.redis_client
        mock_client = AsyncMock()
        redis_mod.redis_client = mock_client

        await redis_mod.close_redis()

        mock_client.close.assert_awaited_once()
        assert redis_mod.redis_client is None

        redis_mod.redis_client = original

    async def test_close_redis_when_none(self):
        import app.database.redis as redis_mod

        original = redis_mod.redis_client
        redis_mod.redis_client = None

        await redis_mod.close_redis()  # Should not raise
        assert redis_mod.redis_client is None

        redis_mod.redis_client = original
