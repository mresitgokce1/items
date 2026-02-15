from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user
from app.database.redis import get_redis
from app.database.session import get_db
from app.users.models import User
from app.users.schemas import (
    RefreshTokenRequest,
    RefreshTokenResponse,
    TokenResponse,
    UserLoginRequest,
    UserProfileUpdateRequest,
    UserRegisterRequest,
    UserResponse,
)
from app.users.service import UserService

router = APIRouter(prefix="/users", tags=["Users"])


async def _get_service(db: AsyncSession = Depends(get_db), redis=Depends(get_redis)):
    return UserService(db, redis)


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(data: UserRegisterRequest, service: UserService = Depends(_get_service)):
    user = await service.register(data)
    return {"success": True, "data": UserResponse.model_validate(user)}


@router.post("/login")
async def login(data: UserLoginRequest, service: UserService = Depends(_get_service)):
    tokens = await service.login(data)
    return {"success": True, "data": TokenResponse(**tokens)}


@router.post("/refresh")
async def refresh(data: RefreshTokenRequest, service: UserService = Depends(_get_service)):
    tokens = await service.refresh_token(data.refresh_token)
    return {"success": True, "data": RefreshTokenResponse(**tokens)}


@router.get("/profile")
async def get_profile(current_user: User = Depends(get_current_user)):
    return {"success": True, "data": UserResponse.model_validate(current_user)}


@router.put("/profile")
async def update_profile(
    data: UserProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    service: UserService = Depends(_get_service),
):
    user = await service.update_profile(current_user, data)
    return {"success": True, "data": UserResponse.model_validate(user)}
