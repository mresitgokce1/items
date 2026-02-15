from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.core.security import hash_password
from app.users.models import User
from app.users.schemas import (
    UserLoginRequest,
    UserProfileUpdateRequest,
    UserRegisterRequest,
)
from app.users.service import UserService


def _make_user(**overrides):
    defaults = {
        "id": uuid4(),
        "email": "test@example.com",
        "password_hash": hash_password("TestPass123!"),
        "first_name": "Test",
        "last_name": "User",
    }
    defaults.update(overrides)
    user = MagicMock(spec=User)
    for k, v in defaults.items():
        setattr(user, k, v)
    return user


def _make_service():
    db = AsyncMock()
    redis = AsyncMock()
    service = UserService(db, redis)
    service.repo = AsyncMock()
    return service


class TestRegister:
    async def test_register_success(self):
        service = _make_service()
        service.repo.get_by_email.return_value = None
        created_user = _make_user()
        service.repo.create.return_value = created_user

        data = UserRegisterRequest(
            email="new@example.com",
            password="SecurePass123!",
            first_name="New",
            last_name="User",
        )
        result = await service.register(data)

        service.repo.get_by_email.assert_awaited_once_with("new@example.com")
        service.repo.create.assert_awaited_once()
        assert result == created_user

    async def test_register_duplicate_email(self):
        service = _make_service()
        service.repo.get_by_email.return_value = _make_user()

        data = UserRegisterRequest(
            email="test@example.com",
            password="SecurePass123!",
            first_name="Test",
            last_name="User",
        )
        with pytest.raises(HTTPException) as exc_info:
            await service.register(data)

        assert exc_info.value.status_code == 400
        assert exc_info.value.detail["error"] == "VALIDATION_ERROR"


class TestLogin:
    async def test_login_success(self):
        service = _make_service()
        user = _make_user(password_hash=hash_password("CorrectPass1!"))
        service.repo.get_by_email.return_value = user

        data = UserLoginRequest(email="test@example.com", password="CorrectPass1!")
        result = await service.login(data)

        assert "access_token" in result
        assert "refresh_token" in result
        assert result["token_type"] == "bearer"
        assert "expires_in" in result
        service.redis.set.assert_awaited_once()

    async def test_login_wrong_password(self):
        service = _make_service()
        user = _make_user(password_hash=hash_password("CorrectPass1!"))
        service.repo.get_by_email.return_value = user

        data = UserLoginRequest(email="test@example.com", password="WrongPass1!")
        with pytest.raises(HTTPException) as exc_info:
            await service.login(data)

        assert exc_info.value.status_code == 401

    async def test_login_user_not_found(self):
        service = _make_service()
        service.repo.get_by_email.return_value = None

        data = UserLoginRequest(email="noone@example.com", password="AnyPass123!")
        with pytest.raises(HTTPException) as exc_info:
            await service.login(data)

        assert exc_info.value.status_code == 401


class TestRefreshToken:
    async def test_refresh_success(self):
        service = _make_service()
        user = _make_user()
        service.redis.get.return_value = str(user.id)
        service.repo.get_by_id.return_value = user

        result = await service.refresh_token("valid-refresh-token")

        assert "access_token" in result
        assert result["token_type"] == "bearer"

    async def test_refresh_invalid_token(self):
        service = _make_service()
        service.redis.get.return_value = None

        with pytest.raises(HTTPException) as exc_info:
            await service.refresh_token("invalid-token")

        assert exc_info.value.status_code == 401

    async def test_refresh_user_not_found(self):
        service = _make_service()
        service.redis.get.return_value = str(uuid4())
        service.repo.get_by_id.return_value = None

        with pytest.raises(HTTPException) as exc_info:
            await service.refresh_token("valid-but-orphan")

        assert exc_info.value.status_code == 401


class TestUpdateProfile:
    async def test_update_profile_success(self):
        service = _make_service()
        user = _make_user()
        updated_user = _make_user(first_name="Updated")
        service.repo.update.return_value = updated_user

        data = UserProfileUpdateRequest(first_name="Updated")
        result = await service.update_profile(user, data)

        service.repo.update.assert_awaited_once()
        assert result == updated_user

    async def test_update_profile_no_changes(self):
        service = _make_service()
        user = _make_user()

        data = UserProfileUpdateRequest()
        result = await service.update_profile(user, data)

        service.repo.update.assert_not_awaited()
        assert result == user
