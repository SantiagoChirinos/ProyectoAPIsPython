from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4

import pytest

from app.domain.entities.product import Product
from app.domain.exceptions import (
    InsufficientStockError,
    InvalidProductDataError,
    InvalidQuantityError,
)


def test_product_entity_normalizes_name_and_quantizes_price() -> None:
    pid = uuid4()
    product = Product(
        id=pid,
        name="  Mechanical Keyboard  ",
        description="RGB backlit",
        price=Decimal("99.999"),
        available_stock=10,
        created_at=datetime.now(timezone.utc),
    )

    assert product.id == pid
    assert product.name == "Mechanical Keyboard"
    assert product.price == Decimal("100.00")
    assert product.available_stock == 10


@pytest.mark.parametrize("bad_name", ["", "   "])
def test_product_entity_rejects_empty_name(bad_name: str) -> None:
    with pytest.raises(InvalidProductDataError):
        Product(
            id=uuid4(),
            name=bad_name,
            description=None,
            price=Decimal("10.00"),
            available_stock=5,
            created_at=datetime.now(timezone.utc),
        )


@pytest.mark.parametrize("bad_price", [Decimal("0"), Decimal("-1.50")])
def test_product_entity_rejects_non_positive_price(bad_price: Decimal) -> None:
    with pytest.raises(InvalidProductDataError):
        Product(
            id=uuid4(),
            name="Mouse",
            description=None,
            price=bad_price,
            available_stock=5,
            created_at=datetime.now(timezone.utc),
        )


def test_product_entity_rejects_negative_stock() -> None:
    with pytest.raises(InvalidProductDataError):
        Product(
            id=uuid4(),
            name="Mouse",
            description=None,
            price=Decimal("10.00"),
            available_stock=-1,
            created_at=datetime.now(timezone.utc),
        )


def test_product_stock_operations() -> None:
    product = Product(
        id=uuid4(),
        name="Monitor",
        description=None,
        price=Decimal("250.00"),
        available_stock=5,
        created_at=datetime.now(timezone.utc),
    )

    assert product.has_sufficient_stock(5) is True
    assert product.has_sufficient_stock(6) is False

    product.decrease_stock(3)
    assert product.available_stock == 2

    with pytest.raises(InvalidQuantityError):
        product.decrease_stock(0)

    with pytest.raises(InsufficientStockError):
        product.decrease_stock(3)

    product.update_stock(15)
    assert product.available_stock == 15

    with pytest.raises(InvalidProductDataError):
        product.update_stock(-2)
