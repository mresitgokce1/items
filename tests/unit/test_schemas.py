import pytest
from pydantic import ValidationError

from app.users.schemas import UserRegisterRequest, UserProfileUpdateRequest
from app.items.schemas import ItemCreateRequest, ItemUpdateRequest


class TestUserRegisterSchema:
    def test_valid_registration(self):
        data = UserRegisterRequest(
            email="test@example.com",
            password="SecurePass123!",
            first_name="John",
            last_name="Doe",
        )
        assert data.email == "test@example.com"

    def test_invalid_email(self):
        with pytest.raises(ValidationError):
            UserRegisterRequest(
                email="not-an-email",
                password="SecurePass123!",
                first_name="John",
                last_name="Doe",
            )

    def test_short_password(self):
        with pytest.raises(ValidationError):
            UserRegisterRequest(
                email="test@example.com",
                password="short",
                first_name="John",
                last_name="Doe",
            )

    def test_empty_first_name(self):
        with pytest.raises(ValidationError):
            UserRegisterRequest(
                email="test@example.com",
                password="SecurePass123!",
                first_name="",
                last_name="Doe",
            )

    def test_empty_last_name(self):
        with pytest.raises(ValidationError):
            UserRegisterRequest(
                email="test@example.com",
                password="SecurePass123!",
                first_name="John",
                last_name="   ",
            )


class TestUserProfileUpdateSchema:
    def test_partial_update(self):
        data = UserProfileUpdateRequest(first_name="Jane")
        assert data.first_name == "Jane"
        assert data.last_name is None

    def test_empty_name_rejected(self):
        with pytest.raises(ValidationError):
            UserProfileUpdateRequest(first_name="")


class TestItemCreateSchema:
    def test_valid_item(self):
        item = ItemCreateRequest(name="Laptop", category="electronics", status="active")
        assert item.name == "Laptop"

    def test_empty_name_rejected(self):
        with pytest.raises(ValidationError):
            ItemCreateRequest(name="", category="electronics", status="active")

    def test_empty_category_rejected(self):
        with pytest.raises(ValidationError):
            ItemCreateRequest(name="Laptop", category="   ", status="active")


class TestItemUpdateSchema:
    def test_partial_update(self):
        item = ItemUpdateRequest(name="New Name")
        assert item.name == "New Name"
        assert item.category is None

    def test_empty_field_rejected(self):
        with pytest.raises(ValidationError):
            ItemUpdateRequest(name="")
