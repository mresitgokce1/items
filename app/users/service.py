import secrets
from uuid import UUID

from fastapi import HTTPException, status
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.security import create_access_token, hash_password, verify_password
from app.users.models import User
from app.users.repository import UserRepository
from app.users.schemas import (
    UserLoginRequest,
    UserProfileUpdateRequest,
    UserRegisterRequest,
)

settings = get_settings()


class UserService:
    def __init__(self, db: AsyncSession, redis: Redis):
        self.repo = UserRepository(db)
        self.redis = redis

    async def register(self, data: UserRegisterRequest) -> User:
        existing = await self.repo.get_by_email(data.email)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "success": False,
                    "error": "VALIDATION_ERROR",
                    "message": "Email already exists",
                    "details": {"field": "email"},
                },
            )
        user = User(
            email=data.email,
            password_hash=hash_password(data.password),
            first_name=data.first_name,
            last_name=data.last_name,
        )
        return await self.repo.create(user)

    async def login(self, data: UserLoginRequest) -> dict:
        user = await self.repo.get_by_email(data.email)
        if not user or not verify_password(data.password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail={
                    "success": False,
                    "error": "UNAUTHORIZED",
                    "message": "Invalid email or password",
                },
            )

        access_token = create_access_token(user.id)
        refresh_token = secrets.token_urlsafe(64)

        await self.redis.set(
            f"refresh_token:{refresh_token}",
            str(user.id),
            ex=settings.REFRESH_TOKEN_EXPIRE_DAYS * 86400,
        )

        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        }

    async def refresh_token(self, refresh_token: str) -> dict:
        user_id = await self.redis.get(f"refresh_token:{refresh_token}")
        if not user_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail={
                    "success": False,
                    "error": "UNAUTHORIZED",
                    "message": "Invalid or expired refresh token",
                },
            )

        user = await self.repo.get_by_id(UUID(user_id))
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail={
                    "success": False,
                    "error": "UNAUTHORIZED",
                    "message": "User not found",
                },
            )

        access_token = create_access_token(user.id)
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        }

    async def update_profile(self, user: User, data: UserProfileUpdateRequest) -> User:
        update_data = data.model_dump(exclude_unset=True)
        if not update_data:
            return user
        return await self.repo.update(user, **update_data)
