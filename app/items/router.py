from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user
from app.database.redis import get_redis
from app.database.session import get_db
from app.items.schemas import ItemCreateRequest, ItemResponse, ItemUpdateRequest
from app.items.service import ItemService
from app.users.models import User

router = APIRouter(prefix="/items", tags=["Items"])
analytics_router = APIRouter(prefix="/items", tags=["Analytics"])


async def _get_service(db: AsyncSession = Depends(get_db), redis=Depends(get_redis)):
    return ItemService(db, redis)


@analytics_router.get("/analytics/category-density")
async def category_density(
    current_user: User = Depends(get_current_user),
    service: ItemService = Depends(_get_service),
):
    data = await service.get_category_density()
    return {"success": True, "data": data}


@router.get("")
async def list_items(
    page: int = Query(1, ge=1),
    per_page: int = Query(10, ge=1, le=100),
    status_filter: Optional[str] = Query(None, alias="status"),
    category: Optional[str] = Query(None),
    sort_by: str = Query("created_at", pattern="^(created_at|name)$"),
    sort_order: str = Query("desc", pattern="^(asc|desc)$"),
    current_user: User = Depends(get_current_user),
    service: ItemService = Depends(_get_service),
):
    data = await service.list_items(
        page=page,
        per_page=per_page,
        status_filter=status_filter,
        category=category,
        sort_by=sort_by,
        sort_order=sort_order,
    )
    return {"success": True, "data": data}


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_item(
    data: ItemCreateRequest,
    current_user: User = Depends(get_current_user),
    service: ItemService = Depends(_get_service),
):
    item = await service.create_item(data, current_user.id)
    return {"success": True, "data": ItemResponse.model_validate(item)}


@router.get("/{item_id}")
async def get_item(
    item_id: UUID,
    current_user: User = Depends(get_current_user),
    service: ItemService = Depends(_get_service),
):
    item = await service.get_item(item_id)
    return {"success": True, "data": ItemResponse.model_validate(item)}


@router.put("/{item_id}")
async def update_item(
    item_id: UUID,
    data: ItemUpdateRequest,
    current_user: User = Depends(get_current_user),
    service: ItemService = Depends(_get_service),
):
    item = await service.update_item(item_id, data, current_user.id)
    return {"success": True, "data": ItemResponse.model_validate(item)}


@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_item(
    item_id: UUID,
    current_user: User = Depends(get_current_user),
    service: ItemService = Depends(_get_service),
):
    await service.delete_item(item_id, current_user.id)
