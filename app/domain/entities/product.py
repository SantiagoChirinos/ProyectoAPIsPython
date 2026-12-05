from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from uuid import UUID

from app.domain.exceptions import (
    InsufficientStockError,
    InvalidProductDataError,
    InvalidQuantityError,
)

_PRICE_QUANT = Decimal("0.01")


@dataclass
class Product:
    """Pure domain entity representing a catalog product and its available stock."""

    id: UUID
    name: str
    description: str | None
    price: Decimal
    available_stock: int
    created_at: datetime

    def __post_init__(self) -> None:
        normalized_name = self.name.strip()
        if not normalized_name:
            raise InvalidProductDataError("Product name cannot be empty.")
        if self.price <= Decimal("0"):
            raise InvalidProductDataError("Product price must be greater than zero.")
        if isinstance(self.available_stock, bool) or self.available_stock < 0:
            raise InvalidProductDataError("Available stock cannot be negative.")
        self.name = normalized_name
        self.price = self.price.quantize(_PRICE_QUANT, rounding=ROUND_HALF_UP)

    def has_sufficient_stock(self, quantity: int) -> bool:
        return quantity > 0 and self.available_stock >= quantity

    def decrease_stock(self, quantity: int) -> None:
        if isinstance(quantity, bool) or quantity <= 0:
            raise InvalidQuantityError("Quantity must be greater than zero.")
        if self.available_stock < quantity:
            raise InsufficientStockError(
                f"Insufficient stock for product '{self.name}': "
                f"available={self.available_stock}, requested={quantity}."
            )
        self.available_stock -= quantity

    def update_stock(self, new_stock: int) -> None:
        if isinstance(new_stock, bool) or new_stock < 0:
            raise InvalidProductDataError("Available stock cannot be negative.")
        self.available_stock = new_stock
