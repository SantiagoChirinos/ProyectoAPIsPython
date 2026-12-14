from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from uuid import UUID, uuid4

from app.domain.enums import OrderStatus
from app.domain.exceptions import (
    EmptyOrderError,
    InvalidQuantityError,
    OrderAlreadyConfirmedError,
    OrderOwnershipError,
)

_MONEY_QUANT = Decimal("0.01")


@dataclass
class OrderItem:
    """Pure domain entity representing a line item within an order."""

    id: UUID
    order_id: UUID
    product_id: UUID
    quantity: int
    unit_price: Decimal

    def __post_init__(self) -> None:
        if isinstance(self.quantity, bool) or self.quantity <= 0:
            raise InvalidQuantityError("Order item quantity must be greater than zero.")
        self.unit_price = self.unit_price.quantize(_MONEY_QUANT, rounding=ROUND_HALF_UP)

    @property
    def subtotal(self) -> Decimal:
        return (self.unit_price * self.quantity).quantize(_MONEY_QUANT, rounding=ROUND_HALF_UP)


@dataclass
class Order:
    """Pure domain entity representing a customer order."""

    id: UUID
    customer_id: UUID
    created_at: datetime
    status: OrderStatus = OrderStatus.PENDING
    items: list[OrderItem] = field(default_factory=list)
    total: Decimal = Decimal("0.00")

    def __post_init__(self) -> None:
        self.total = self.total.quantize(_MONEY_QUANT, rounding=ROUND_HALF_UP)

    def ensure_owned_by(self, customer_id: UUID) -> None:
        if self.customer_id != customer_id:
            raise OrderOwnershipError("You do not have permission to access this order.")

    def recalculate_total(self) -> None:
        total = sum((item.subtotal for item in self.items), Decimal("0.00"))
        self.total = total.quantize(_MONEY_QUANT, rounding=ROUND_HALF_UP)

    def add_item(self, product_id: UUID, quantity: int, unit_price: Decimal) -> None:
        if self.status == OrderStatus.CONFIRMED:
            raise OrderAlreadyConfirmedError("Confirmed orders cannot be modified.")
        if isinstance(quantity, bool) or quantity <= 0:
            raise InvalidQuantityError("Order item quantity must be greater than zero.")

        for existing in self.items:
            if existing.product_id == product_id:
                existing.quantity += quantity
                existing.unit_price = unit_price.quantize(_MONEY_QUANT, rounding=ROUND_HALF_UP)
                self.recalculate_total()
                return

        self.items.append(
            OrderItem(
                id=uuid4(),
                order_id=self.id,
                product_id=product_id,
                quantity=quantity,
                unit_price=unit_price,
            )
        )
        self.recalculate_total()

    def ensure_can_be_confirmed(self) -> None:
        """Check RN-02 and RN-05 without changing the order."""
        if self.status == OrderStatus.CONFIRMED:
            raise OrderAlreadyConfirmedError("Order has already been confirmed.")
        if not self.items:
            raise EmptyOrderError("Cannot confirm an empty order.")

    def confirm(self) -> None:
        self.ensure_can_be_confirmed()
        self.recalculate_total()
        self.status = OrderStatus.CONFIRMED
