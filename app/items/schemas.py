from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, field_validator


class ItemCreateRequest(BaseModel):
    name: str
    category: str
    status: str

    @field_validator("name", "category", "status")
    @classmethod
    def validate_non_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Field must be a non-empty string")
        return v.strip()


class ItemUpdateRequest(BaseModel):
    name: Optional[str] = None
    category: Optional[str] = None
    status: Optional[str] = None

    @field_validator("name", "category", "status")
    @classmethod
    def validate_non_empty(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and (not v or not v.strip()):
            raise ValueError("Field must be a non-empty string")
        return v.strip() if v else v


class ItemResponse(BaseModel):
    id: UUID
    name: str
    category: str
    status: str
    user_id: UUID
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class PaginationMeta(BaseModel):
    page: int
    per_page: int
    total_items: int
    total_pages: int


class PaginatedItemsResponse(BaseModel):
    items: list[ItemResponse]
    pagination: PaginationMeta


class CategoryDensity(BaseModel):
    category: str
    count: int
    percentage: float


class CategoryDensityResponse(BaseModel):
    total_items: int
    categories: list[CategoryDensity]
