from typing import Optional
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.items.models import Item


class ItemRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_id(self, item_id: UUID) -> Optional[Item]:
        result = await self.db.execute(select(Item).where(Item.id == item_id))
        return result.scalar_one_or_none()

    async def create(self, item: Item) -> Item:
        self.db.add(item)
        await self.db.flush()
        await self.db.refresh(item)
        return item

    async def update(self, item: Item, **kwargs) -> Item:
        for key, value in kwargs.items():
            if value is not None:
                setattr(item, key, value)
        await self.db.flush()
        await self.db.refresh(item)
        return item

    async def delete(self, item: Item) -> None:
        await self.db.delete(item)
        await self.db.flush()

    async def list_items(
        self,
        page: int = 1,
        per_page: int = 10,
        status: Optional[str] = None,
        category: Optional[str] = None,
        sort_by: str = "created_at",
        sort_order: str = "desc",
    ) -> tuple[list[Item], int]:
        query = select(Item)
        count_query = select(func.count(Item.id))

        if status:
            query = query.where(Item.status == status)
            count_query = count_query.where(Item.status == status)
        if category:
            query = query.where(Item.category == category)
            count_query = count_query.where(Item.category == category)

        sort_column = getattr(Item, sort_by, Item.created_at)
        if sort_order == "asc":
            query = query.order_by(sort_column.asc())
        else:
            query = query.order_by(sort_column.desc())

        offset = (page - 1) * per_page
        query = query.offset(offset).limit(per_page)

        result = await self.db.execute(query)
        items = list(result.scalars().all())

        count_result = await self.db.execute(count_query)
        total = count_result.scalar_one()

        return items, total

    async def get_category_density(self) -> list[dict]:
        query = (
            select(Item.category, func.count(Item.id).label("count"))
            .group_by(Item.category)
            .order_by(func.count(Item.id).desc())
        )
        result = await self.db.execute(query)
        return [{"category": row.category, "count": row.count} for row in result.all()]
