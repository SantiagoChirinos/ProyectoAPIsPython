from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field


class CreateProductRequest(BaseModel):
    """Request schema for creating a product."""

    name: str = Field(min_length=1, max_length=200)
    description: str | None = None
    price: Decimal = Field(gt=0)
    available_stock: int = Field(ge=0)


class UpdateProductStockRequest(BaseModel):
    """Request schema for updating product stock."""

    available_stock: int = Field(ge=0)


class ProductResponse(BaseModel):
    """Public product response schema."""

    id: UUID
    name: str
    description: str | None
    price: Decimal
    available_stock: int
    created_at: datetime


class ProductStockResponse(BaseModel):
    """Stock availability response schema."""

    product_id: UUID
    name: str
    available_stock: int
    in_stock: bool
