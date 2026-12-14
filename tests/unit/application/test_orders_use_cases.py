"""Pruebas unitarias de los casos de uso de pedidos (RN-01 a RN-07) con fakes en memoria."""
from decimal import Decimal
from uuid import UUID, uuid4

import pytest

from app.application.dtos.order_dtos import AddOrderItemInput
from app.application.dtos.product_dtos import CreateProductInput
from app.application.use_cases.orders.add_order_item import AddOrderItemUseCase
from app.application.use_cases.orders.confirm_order import ConfirmOrderUseCase
from app.application.use_cases.orders.create_order import CreateOrderUseCase
from app.application.use_cases.orders.get_order import GetOrderUseCase
from app.application.use_cases.orders.list_orders import ListOrdersUseCase
from app.application.use_cases.products.create_product import CreateProductUseCase
from app.domain.enums import OrderStatus, UserRole
from app.domain.exceptions import (
    EmptyOrderError,
    ForbiddenRoleError,
    InsufficientStockError,
    InvalidQuantityError,
    OrderAlreadyConfirmedError,
    OrderOwnershipError,
)
from tests.unit.application.conftest import Fakes

ALICE_ID = uuid4()
BOB_ID = uuid4()


def _create_product(fakes: Fakes, name: str, price: str, stock: int) -> UUID:
    product = CreateProductUseCase(fakes.products, fakes.clock).execute(
        CreateProductInput(name=name, description=None, price=Decimal(price), available_stock=stock),
        actor_role=UserRole.ADMIN,
    )
    return product.id


def _create_order(fakes: Fakes, customer_id: UUID = ALICE_ID) -> UUID:
    order = CreateOrderUseCase(fakes.orders, fakes.clock).execute(
        customer_id=customer_id, actor_role=UserRole.CUSTOMER
    )
    return order.id


def _add_item(fakes: Fakes, order_id: UUID, product_id: UUID, quantity: int, actor_id=ALICE_ID):
    return AddOrderItemUseCase(fakes.uow).execute(
        AddOrderItemInput(order_id=order_id, product_id=product_id, quantity=quantity),
        actor_id=actor_id,
        actor_role=UserRole.CUSTOMER,
    )


def _confirm(fakes: Fakes, order_id: UUID, actor_id: UUID = ALICE_ID):
    return ConfirmOrderUseCase(fakes.uow).execute(
        order_id=order_id, actor_id=actor_id, actor_role=UserRole.CUSTOMER
    )


# --- Creación ------------------------------------------------------------------------


def test_customer_creates_pending_order_with_uuid_and_zero_total(fakes: Fakes) -> None:
    order = CreateOrderUseCase(fakes.orders, fakes.clock).execute(
        customer_id=ALICE_ID, actor_role=UserRole.CUSTOMER
    )

    assert isinstance(order.id, UUID)
    assert order.customer_id == ALICE_ID
    assert order.status == OrderStatus.PENDING
    assert order.total == Decimal("0.00")


def test_admin_cannot_create_order(fakes: Fakes) -> None:
    with pytest.raises(ForbiddenRoleError):
        CreateOrderUseCase(fakes.orders, fakes.clock).execute(
            customer_id=uuid4(), actor_role=UserRole.ADMIN
        )


# --- RN-01 y RN-06 ---------------------------------------------------------------------


@pytest.mark.parametrize("quantity", [0, -1], ids=["zero", "negative"])
def test_add_item_rejects_non_positive_quantity(fakes: Fakes, quantity: int) -> None:
    product_id = _create_product(fakes, "Keyboard", "50.00", 10)
    order_id = _create_order(fakes)

    with pytest.raises(InvalidQuantityError):
        _add_item(fakes, order_id, product_id, quantity)

    assert fakes.orders.get_by_id(order_id).items == []


def test_add_item_calculates_total_from_price_and_quantity(fakes: Fakes) -> None:
    keyboard = _create_product(fakes, "Keyboard", "50.00", 10)
    mouse = _create_product(fakes, "Mouse", "25.00", 2)
    order_id = _create_order(fakes)

    _add_item(fakes, order_id, keyboard, 3)
    updated = _add_item(fakes, order_id, mouse, 5)

    assert updated.total == Decimal("275.00")


# --- RN-02, RN-03, RN-04 y RN-05 ------------------------------------------------------


def test_confirm_empty_order_raises_empty_order_error(fakes: Fakes) -> None:
    order_id = _create_order(fakes)

    with pytest.raises(EmptyOrderError):
        _confirm(fakes, order_id)


def test_confirm_with_insufficient_stock_rolls_back_all_products(fakes: Fakes) -> None:
    keyboard = _create_product(fakes, "Keyboard", "50.00", 10)
    mouse = _create_product(fakes, "Mouse", "25.00", 2)
    order_id = _create_order(fakes)
    _add_item(fakes, order_id, keyboard, 3)
    _add_item(fakes, order_id, mouse, 5)

    with pytest.raises(InsufficientStockError):
        _confirm(fakes, order_id)

    # Atomicidad: el teclado (con stock suficiente) tampoco se descuenta.
    assert fakes.products.get_by_id(keyboard).available_stock == 10
    assert fakes.products.get_by_id(mouse).available_stock == 2
    assert fakes.orders.get_by_id(order_id).status == OrderStatus.PENDING


def test_confirm_valid_order_reduces_stock_of_each_product(fakes: Fakes) -> None:
    keyboard = _create_product(fakes, "Keyboard", "50.00", 10)
    mouse = _create_product(fakes, "Mouse", "25.00", 5)
    order_id = _create_order(fakes)
    _add_item(fakes, order_id, keyboard, 3)
    _add_item(fakes, order_id, mouse, 5)

    confirmed = _confirm(fakes, order_id)

    assert confirmed.status == OrderStatus.CONFIRMED
    assert fakes.products.get_by_id(keyboard).available_stock == 7
    assert fakes.products.get_by_id(mouse).available_stock == 0


@pytest.fixture
def confirmed_order(fakes: Fakes) -> tuple[UUID, UUID]:
    """Pedido de Alice ya confirmado: devuelve (order_id, product_id)."""
    product_id = _create_product(fakes, "Keyboard", "50.00", 10)
    order_id = _create_order(fakes)
    _add_item(fakes, order_id, product_id, 3)
    _confirm(fakes, order_id)
    return order_id, product_id


def test_reconfirm_confirmed_order_raises_and_keeps_stock(
    fakes: Fakes, confirmed_order: tuple[UUID, UUID]
) -> None:
    order_id, product_id = confirmed_order

    with pytest.raises(OrderAlreadyConfirmedError):
        _confirm(fakes, order_id)

    assert fakes.products.get_by_id(product_id).available_stock == 7


def test_add_item_locks_the_order_and_commits_in_one_transaction(fakes: Fakes) -> None:
    """H-08: el pedido se lee con FOR UPDATE para serializarse con la confirmación."""
    product_id = _create_product(fakes, "Keyboard", "50.00", 10)
    order_id = _create_order(fakes)

    _add_item(fakes, order_id, product_id, 2)

    assert fakes.orders.locked_reads == [order_id]
    assert fakes.uow.commits == 1


def test_add_item_does_not_commit_when_a_rule_fails(fakes: Fakes) -> None:
    product_id = _create_product(fakes, "Keyboard", "50.00", 10)
    order_id = _create_order(fakes)

    with pytest.raises(InvalidQuantityError):
        _add_item(fakes, order_id, product_id, 0)

    assert fakes.uow.commits == 0
    assert fakes.orders.get_by_id(order_id).items == []


def test_add_item_to_confirmed_order_raises(
    fakes: Fakes, confirmed_order: tuple[UUID, UUID]
) -> None:
    order_id, product_id = confirmed_order

    with pytest.raises(OrderAlreadyConfirmedError):
        _add_item(fakes, order_id, product_id, 1)


# --- RN-07: propiedad del pedido ------------------------------------------------------


def test_customer_cannot_read_another_customers_order(fakes: Fakes) -> None:
    order_id = _create_order(fakes, ALICE_ID)

    with pytest.raises(OrderOwnershipError):
        GetOrderUseCase(fakes.orders).execute(
            order_id=order_id, actor_id=BOB_ID, actor_role=UserRole.CUSTOMER
        )


def test_customer_cannot_add_items_to_another_customers_order(fakes: Fakes) -> None:
    product_id = _create_product(fakes, "Keyboard", "50.00", 10)
    order_id = _create_order(fakes, ALICE_ID)

    with pytest.raises(OrderOwnershipError):
        _add_item(fakes, order_id, product_id, 1, actor_id=BOB_ID)


def test_customer_cannot_confirm_another_customers_order(fakes: Fakes) -> None:
    product_id = _create_product(fakes, "Keyboard", "50.00", 10)
    order_id = _create_order(fakes, ALICE_ID)
    _add_item(fakes, order_id, product_id, 1)

    with pytest.raises(OrderOwnershipError):
        _confirm(fakes, order_id, actor_id=BOB_ID)

    assert fakes.products.get_by_id(product_id).available_stock == 10


def test_customer_lists_only_own_orders(fakes: Fakes) -> None:
    alice_order = _create_order(fakes, ALICE_ID)

    bob_orders = ListOrdersUseCase(fakes.orders).execute(actor_id=BOB_ID, actor_role=UserRole.CUSTOMER)
    alice_orders = ListOrdersUseCase(fakes.orders).execute(
        actor_id=ALICE_ID, actor_role=UserRole.CUSTOMER
    )

    assert bob_orders == []
    assert [order.id for order in alice_orders] == [alice_order]


def test_admin_can_read_and_list_any_order(fakes: Fakes) -> None:
    alice_order = _create_order(fakes, ALICE_ID)
    _create_order(fakes, BOB_ID)

    read = GetOrderUseCase(fakes.orders).execute(
        order_id=alice_order, actor_id=uuid4(), actor_role=UserRole.ADMIN
    )
    listed = ListOrdersUseCase(fakes.orders).execute(actor_id=uuid4(), actor_role=UserRole.ADMIN)

    assert read.id == alice_order
    assert len(listed) == 2
