from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from app.domain.entities.order import Order
from app.domain.enums import OrderStatus


@dataclass(frozen=True)
class AddOrderItemInput:
    """Input DTO for adding a product item to an order."""

    order_id: UUID
    product_id: UUID
    quantity: int


@dataclass(frozen=True)
class OrderItemOutput:
    """Output DTO representing a line item of an order."""

    id: UUID
    product_id: UUID
    quantity: int
    unit_price: Decimal
    subtotal: Decimal


@dataclass(frozen=True)
class OrderOutput:
    """Output DTO representing an order."""

    id: UUID
    customer_id: UUID
    created_at: datetime
    status: OrderStatus
    items: list[OrderItemOutput]
    total: Decimal


def order_to_output(order: Order) -> OrderOutput:
    """Map an Order domain entity to OrderOutput DTO."""
    return OrderOutput(
        id=order.id,
        customer_id=order.customer_id,
        created_at=order.created_at,
        status=order.status,
        items=[
            OrderItemOutput(
                id=item.id,
                product_id=item.product_id,
                quantity=item.quantity,
                unit_price=item.unit_price,
                subtotal=item.subtotal,
            )
            for item in order.items
        ],
        total=order.total,
    )
