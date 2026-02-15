import pytest
from httpx import AsyncClient
from uuid import uuid4

from app.items.models import Item
from app.users.models import User
from sqlalchemy.ext.asyncio import AsyncSession


@pytest.fixture
async def sample_items(db_session: AsyncSession, test_user: User):
    items = []
    categories = ["electronics", "electronics", "clothing", "clothing", "clothing", "books"]
    for i, cat in enumerate(categories):
        item = Item(
            id=uuid4(),
            name=f"Item {i+1}",
            category=cat,
            status="active" if i % 2 == 0 else "inactive",
            user_id=test_user.id,
        )
        db_session.add(item)
        items.append(item)
    await db_session.commit()
    for item in items:
        await db_session.refresh(item)
    return items


@pytest.mark.asyncio
class TestItemCRUD:
    async def test_create_item(self, client: AsyncClient, auth_headers: dict):
        response = await client.post(
            "/api/items",
            headers=auth_headers,
            json={"name": "Laptop", "category": "electronics", "status": "active"},
        )
        assert response.status_code == 201
        data = response.json()
        assert data["success"] is True
        assert data["data"]["name"] == "Laptop"
        assert data["data"]["category"] == "electronics"
        assert "id" in data["data"]
        assert "user_id" in data["data"]

    async def test_create_item_unauthorized(self, client: AsyncClient):
        response = await client.post(
            "/api/items",
            json={"name": "Laptop", "category": "electronics", "status": "active"},
        )
        assert response.status_code == 403

    async def test_get_item(self, client: AsyncClient, auth_headers: dict, sample_items: list):
        item = sample_items[0]
        response = await client.get(f"/api/items/{item.id}", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["data"]["id"] == str(item.id)

    async def test_get_item_not_found(self, client: AsyncClient, auth_headers: dict):
        response = await client.get(f"/api/items/{uuid4()}", headers=auth_headers)
        assert response.status_code == 404

    async def test_update_item(self, client: AsyncClient, auth_headers: dict, sample_items: list):
        item = sample_items[0]
        response = await client.put(
            f"/api/items/{item.id}",
            headers=auth_headers,
            json={"name": "Updated Laptop"},
        )
        assert response.status_code == 200
        assert response.json()["data"]["name"] == "Updated Laptop"

    async def test_update_other_users_item(self, client: AsyncClient, db_session: AsyncSession):
        other_user = User(
            id=uuid4(),
            email="other@example.com",
            password_hash="fakehash",
            first_name="Other",
            last_name="User",
        )
        db_session.add(other_user)
        await db_session.commit()

        item = Item(
            id=uuid4(),
            name="Other Item",
            category="other",
            status="active",
            user_id=other_user.id,
        )
        db_session.add(item)
        await db_session.commit()

        from app.core.security import create_access_token

        other_token = create_access_token(uuid4())
        headers = {"Authorization": f"Bearer {other_token}"}

        response = await client.put(
            f"/api/items/{item.id}",
            headers=headers,
            json={"name": "Hacked"},
        )
        assert response.status_code in (401, 403)

    async def test_delete_item(self, client: AsyncClient, auth_headers: dict, sample_items: list):
        item = sample_items[0]
        response = await client.delete(f"/api/items/{item.id}", headers=auth_headers)
        assert response.status_code == 204

        response = await client.get(f"/api/items/{item.id}", headers=auth_headers)
        assert response.status_code == 404


@pytest.mark.asyncio
class TestItemListing:
    async def test_list_items(self, client: AsyncClient, auth_headers: dict, sample_items: list):
        response = await client.get("/api/items", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "items" in data["data"]
        assert "pagination" in data["data"]

    async def test_list_items_pagination(self, client: AsyncClient, auth_headers: dict, sample_items: list):
        response = await client.get("/api/items?page=1&per_page=2", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()["data"]
        assert len(data["items"]) == 2
        assert data["pagination"]["per_page"] == 2
        assert data["pagination"]["total_items"] == 6

    async def test_list_items_filter_by_status(self, client: AsyncClient, auth_headers: dict, sample_items: list):
        response = await client.get("/api/items?status=active", headers=auth_headers)
        assert response.status_code == 200
        items = response.json()["data"]["items"]
        for item in items:
            assert item["status"] == "active"

    async def test_list_items_filter_by_category(self, client: AsyncClient, auth_headers: dict, sample_items: list):
        response = await client.get("/api/items?category=electronics", headers=auth_headers)
        assert response.status_code == 200
        items = response.json()["data"]["items"]
        for item in items:
            assert item["category"] == "electronics"

    async def test_list_items_sort(self, client: AsyncClient, auth_headers: dict, sample_items: list):
        response = await client.get("/api/items?sort_by=name&sort_order=asc", headers=auth_headers)
        assert response.status_code == 200
        items = response.json()["data"]["items"]
        names = [i["name"] for i in items]
        assert names == sorted(names)


@pytest.mark.asyncio
class TestCategoryDensity:
    async def test_category_density(self, client: AsyncClient, auth_headers: dict, sample_items: list):
        response = await client.get("/api/items/analytics/category-density", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()["data"]
        assert data["total_items"] == 6
        assert len(data["categories"]) == 3

        percentages = sum(c["percentage"] for c in data["categories"])
        assert abs(percentages - 100.0) < 0.5

    async def test_category_density_unauthorized(self, client: AsyncClient):
        response = await client.get("/api/items/analytics/category-density")
        assert response.status_code == 403
