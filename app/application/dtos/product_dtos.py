from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from uuid import UUID


@dataclass(frozen=True)
class CreateProductInput:
    """Input DTO for creating a product."""

    name: str
    description: str | None
    price: Decimal
    available_stock: int


@dataclass(frozen=True)
class UpdateProductStockInput:
    """Input DTO for updating product stock."""

    product_id: UUID
    available_stock: int


@dataclass(frozen=True)
class ProductOutput:
    """Output DTO representing a product."""

    id: UUID
    name: str
    description: str | None
    price: Decimal
    available_stock: int
    created_at: datetime


@dataclass(frozen=True)
class ProductStockOutput:
    """Output DTO representing a product's stock availability."""

    product_id: UUID
    name: str
    available_stock: int
    in_stock: bool
