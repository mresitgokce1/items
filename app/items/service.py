import json
import math
from typing import Optional
from uuid import UUID

from fastapi import HTTPException, status
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.items.models import Item
from app.items.repository import ItemRepository
from app.items.schemas import (
    CategoryDensity,
    CategoryDensityResponse,
    ItemCreateRequest,
    ItemUpdateRequest,
    PaginatedItemsResponse,
    PaginationMeta,
)


class ItemService:
    CACHE_KEY = "cache:analytics:category_density"
    CACHE_TTL = 300

    def __init__(self, db: AsyncSession, redis: Redis):
        self.repo = ItemRepository(db)
        self.redis = redis

    async def create_item(self, data: ItemCreateRequest, user_id: UUID) -> Item:
        item = Item(
            name=data.name,
            category=data.category,
            status=data.status,
            user_id=user_id,
        )
        return await self.repo.create(item)

    async def get_item(self, item_id: UUID) -> Item:
        item = await self.repo.get_by_id(item_id)
        if not item:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={
                    "success": False,
                    "error": "NOT_FOUND",
                    "message": "Item not found",
                },
            )
        return item

    async def update_item(self, item_id: UUID, data: ItemUpdateRequest, user_id: UUID) -> Item:
        item = await self.get_item(item_id)
        if item.user_id != user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "success": False,
                    "error": "FORBIDDEN",
                    "message": "You can only update your own items",
                },
            )
        update_data = data.model_dump(exclude_unset=True)
        if not update_data:
            return item
        return await self.repo.update(item, **update_data)

    async def delete_item(self, item_id: UUID, user_id: UUID) -> None:
        item = await self.get_item(item_id)
        if item.user_id != user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "success": False,
                    "error": "FORBIDDEN",
                    "message": "You can only delete your own items",
                },
            )
        await self.repo.delete(item)

    async def list_items(
        self,
        page: int = 1,
        per_page: int = 10,
        status_filter: Optional[str] = None,
        category: Optional[str] = None,
        sort_by: str = "created_at",
        sort_order: str = "desc",
    ) -> PaginatedItemsResponse:
        items, total = await self.repo.list_items(
            page=page,
            per_page=per_page,
            status=status_filter,
            category=category,
            sort_by=sort_by,
            sort_order=sort_order,
        )
        total_pages = math.ceil(total / per_page) if total > 0 else 0
        return PaginatedItemsResponse(
            items=items,
            pagination=PaginationMeta(
                page=page,
                per_page=per_page,
                total_items=total,
                total_pages=total_pages,
            ),
        )

    async def get_category_density(self) -> CategoryDensityResponse:
        cached = await self.redis.get(self.CACHE_KEY)
        if cached:
            data = json.loads(cached)
            return CategoryDensityResponse(**data)

        rows = await self.repo.get_category_density()
        total = sum(r["count"] for r in rows)
        categories = [
            CategoryDensity(
                category=r["category"],
                count=r["count"],
                percentage=round((r["count"] / total) * 100, 1) if total > 0 else 0,
            )
            for r in rows
        ]
        response = CategoryDensityResponse(total_items=total, categories=categories)

        await self.redis.set(
            self.CACHE_KEY,
            response.model_dump_json(),
            ex=self.CACHE_TTL,
        )

        return response
