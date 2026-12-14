from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4

import pytest

from app.domain.entities.order import Order
from app.domain.enums import OrderStatus
from app.domain.exceptions import (
    EmptyOrderError,
    InvalidQuantityError,
    OrderAlreadyConfirmedError,
    OrderOwnershipError,
)


def test_order_starts_pending_with_zero_total_and_calculates_total() -> None:
    customer_id = uuid4()
    order = Order(
        id=uuid4(),
        customer_id=customer_id,
        created_at=datetime.now(timezone.utc),
    )

    assert order.status == OrderStatus.PENDING
    assert order.total == Decimal("0.00")

    p1 = uuid4()
    p2 = uuid4()
    order.add_item(product_id=p1, quantity=2, unit_price=Decimal("10.50"))
    order.add_item(product_id=p1, quantity=1, unit_price=Decimal("10.50"))
    order.add_item(product_id=p2, quantity=3, unit_price=Decimal("5.00"))

    assert len(order.items) == 2
    assert order.items[0].quantity == 3
    assert order.total == Decimal("46.50")


@pytest.mark.parametrize("bad_qty", [0, -1, -10])
def test_order_rejects_non_positive_quantity(bad_qty: int) -> None:
    order = Order(
        id=uuid4(),
        customer_id=uuid4(),
        created_at=datetime.now(timezone.utc),
    )

    with pytest.raises(InvalidQuantityError):
        order.add_item(product_id=uuid4(), quantity=bad_qty, unit_price=Decimal("10.00"))


def test_order_confirm_rules_empty_and_already_confirmed() -> None:
    order = Order(
        id=uuid4(),
        customer_id=uuid4(),
        created_at=datetime.now(timezone.utc),
    )

    with pytest.raises(EmptyOrderError):
        order.confirm()

    order.add_item(product_id=uuid4(), quantity=2, unit_price=Decimal("15.00"))
    order.confirm()
    assert order.status == OrderStatus.CONFIRMED

    with pytest.raises(OrderAlreadyConfirmedError):
        order.confirm()

    with pytest.raises(OrderAlreadyConfirmedError):
        order.add_item(product_id=uuid4(), quantity=1, unit_price=Decimal("5.00"))


def test_ensure_can_be_confirmed_checks_rules_without_changing_state() -> None:
    order = Order(id=uuid4(), customer_id=uuid4(), created_at=datetime.now(timezone.utc))

    with pytest.raises(EmptyOrderError):
        order.ensure_can_be_confirmed()

    order.add_item(product_id=uuid4(), quantity=1, unit_price=Decimal("10.00"))
    order.ensure_can_be_confirmed()
    assert order.status == OrderStatus.PENDING

    order.confirm()
    with pytest.raises(OrderAlreadyConfirmedError):
        order.ensure_can_be_confirmed()


def test_order_ownership_validation() -> None:
    owner_id = uuid4()
    other_id = uuid4()
    order = Order(
        id=uuid4(),
        customer_id=owner_id,
        created_at=datetime.now(timezone.utc),
    )

    order.ensure_owned_by(owner_id)
    with pytest.raises(OrderOwnershipError):
        order.ensure_owned_by(other_id)
