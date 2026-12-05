from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel

from app.application.dtos.order_dtos import OrderOutput
from app.domain.enums import OrderStatus


class AddOrderItemRequest(BaseModel):
    """Request schema for adding a product item to an order."""

    product_id: UUID
    quantity: int


class OrderItemResponse(BaseModel):
    """Order line item response schema."""

    id: UUID
    product_id: UUID
    quantity: int
    unit_price: Decimal
    subtotal: Decimal


class OrderResponse(BaseModel):
    """Order response schema."""

    id: UUID
    customer_id: UUID
    created_at: datetime
    status: OrderStatus
    items: list[OrderItemResponse]
    total: Decimal

    @classmethod
    def from_output(cls, output: OrderOutput) -> "OrderResponse":
        return cls(
            id=output.id,
            customer_id=output.customer_id,
            created_at=output.created_at,
            status=output.status,
            items=[
                OrderItemResponse(
                    id=item.id,
                    product_id=item.product_id,
                    quantity=item.quantity,
                    unit_price=item.unit_price,
                    subtotal=item.subtotal,
                )
                for item in output.items
            ],
            total=output.total,
        )
