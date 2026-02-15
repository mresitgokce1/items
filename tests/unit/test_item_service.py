import json
from unittest.mock import AsyncMock, MagicMock, patch, PropertyMock
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.items.models import Item
from app.items.schemas import (
    CategoryDensityResponse,
    ItemCreateRequest,
    ItemUpdateRequest,
)
from app.items.service import ItemService


def _make_item(**overrides):
    defaults = {
        "id": uuid4(),
        "name": "Test Item",
        "category": "electronics",
        "status": "active",
        "user_id": uuid4(),
        "created_at": "2026-01-01T00:00:00+00:00",
        "updated_at": "2026-01-01T00:00:00+00:00",
    }
    defaults.update(overrides)
    item = MagicMock(spec=Item)
    for k, v in defaults.items():
        setattr(item, k, v)
    return item


def _make_service():
    db = AsyncMock()
    redis = AsyncMock()
    service = ItemService(db, redis)
    service.repo = AsyncMock()
    return service


class TestCreateItem:
    async def test_create_item_success(self):
        service = _make_service()
        created_item = _make_item()
        service.repo.create.return_value = created_item

        data = ItemCreateRequest(name="Laptop", category="electronics", status="active")
        result = await service.create_item(data, uuid4())

        service.repo.create.assert_awaited_once()
        assert result == created_item


class TestGetItem:
    async def test_get_item_found(self):
        service = _make_service()
        item = _make_item()
        service.repo.get_by_id.return_value = item

        result = await service.get_item(item.id)
        assert result == item

    async def test_get_item_not_found(self):
        service = _make_service()
        service.repo.get_by_id.return_value = None

        with pytest.raises(HTTPException) as exc_info:
            await service.get_item(uuid4())

        assert exc_info.value.status_code == 404


class TestUpdateItem:
    async def test_update_item_success(self):
        service = _make_service()
        user_id = uuid4()
        item = _make_item(user_id=user_id)
        updated_item = _make_item(user_id=user_id, name="Updated")
        service.repo.get_by_id.return_value = item
        service.repo.update.return_value = updated_item

        data = ItemUpdateRequest(name="Updated")
        result = await service.update_item(item.id, data, user_id)

        service.repo.update.assert_awaited_once()
        assert result == updated_item

    async def test_update_item_forbidden(self):
        service = _make_service()
        item = _make_item(user_id=uuid4())
        service.repo.get_by_id.return_value = item

        data = ItemUpdateRequest(name="Hacked")
        with pytest.raises(HTTPException) as exc_info:
            await service.update_item(item.id, data, uuid4())

        assert exc_info.value.status_code == 403

    async def test_update_item_no_changes(self):
        service = _make_service()
        user_id = uuid4()
        item = _make_item(user_id=user_id)
        service.repo.get_by_id.return_value = item

        data = ItemUpdateRequest()
        result = await service.update_item(item.id, data, user_id)

        service.repo.update.assert_not_awaited()
        assert result == item


class TestDeleteItem:
    async def test_delete_item_success(self):
        service = _make_service()
        user_id = uuid4()
        item = _make_item(user_id=user_id)
        service.repo.get_by_id.return_value = item

        await service.delete_item(item.id, user_id)

        service.repo.delete.assert_awaited_once_with(item)

    async def test_delete_item_forbidden(self):
        service = _make_service()
        item = _make_item(user_id=uuid4())
        service.repo.get_by_id.return_value = item

        with pytest.raises(HTTPException) as exc_info:
            await service.delete_item(item.id, uuid4())

        assert exc_info.value.status_code == 403


class TestListItems:
    async def test_list_items(self):
        service = _make_service()
        items = [_make_item() for _ in range(3)]
        service.repo.list_items.return_value = (items, 3)

        result = await service.list_items(page=1, per_page=10)

        assert result.pagination.total_items == 3
        assert result.pagination.total_pages == 1
        assert result.pagination.page == 1

    async def test_list_items_empty(self):
        service = _make_service()
        service.repo.list_items.return_value = ([], 0)

        result = await service.list_items(page=1, per_page=10)

        assert result.pagination.total_items == 0
        assert result.pagination.total_pages == 0

    async def test_list_items_with_filters(self):
        service = _make_service()
        service.repo.list_items.return_value = ([_make_item()], 1)

        result = await service.list_items(
            page=1, per_page=5, status_filter="active", category="electronics",
            sort_by="name", sort_order="asc"
        )

        service.repo.list_items.assert_awaited_once_with(
            page=1, per_page=5, status="active", category="electronics",
            sort_by="name", sort_order="asc"
        )
        assert result.pagination.total_items == 1


class TestCategoryDensity:
    async def test_category_density_from_db(self):
        service = _make_service()
        service.redis.get.return_value = None
        service.repo.get_category_density.return_value = [
            {"category": "electronics", "count": 5},
            {"category": "clothing", "count": 3},
        ]

        result = await service.get_category_density()

        assert isinstance(result, CategoryDensityResponse)
        assert result.total_items == 8
        assert len(result.categories) == 2
        assert result.categories[0].category == "electronics"
        assert result.categories[0].percentage == 62.5
        service.redis.set.assert_awaited_once()

    async def test_category_density_from_cache(self):
        service = _make_service()
        cached_data = {
            "total_items": 8,
            "categories": [
                {"category": "electronics", "count": 5, "percentage": 62.5},
                {"category": "clothing", "count": 3, "percentage": 37.5},
            ],
        }
        service.redis.get.return_value = json.dumps(cached_data)

        result = await service.get_category_density()

        assert isinstance(result, CategoryDensityResponse)
        assert result.total_items == 8
        service.repo.get_category_density.assert_not_awaited()

    async def test_category_density_empty(self):
        service = _make_service()
        service.redis.get.return_value = None
        service.repo.get_category_density.return_value = []

        result = await service.get_category_density()

        assert result.total_items == 0
        assert len(result.categories) == 0
