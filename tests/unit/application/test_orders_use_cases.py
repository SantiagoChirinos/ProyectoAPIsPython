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
from tests.fakes.in_memory_auth import FixedClock, InMemoryUserRepository
from tests.fakes.in_memory_orders import InMemoryOrderRepository, InMemoryUnitOfWork
from tests.fakes.in_memory_products import InMemoryProductRepository


def _setup_fakes():
    users = InMemoryUserRepository()
    products = InMemoryProductRepository()
    orders = InMemoryOrderRepository()
    clock = FixedClock()
    uow = InMemoryUnitOfWork(users=users, products=products, orders=orders)
    return users, products, orders, clock, uow


def test_create_order_and_add_items_and_confirm_atomically() -> None:
    _, products, orders, clock, uow = _setup_fakes()
    p1 = CreateProductUseCase(products, clock).execute(
        CreateProductInput(name="Keyboard", description=None, price=Decimal("50.00"), available_stock=10),
        actor_role=UserRole.ADMIN,
    )
    p2 = CreateProductUseCase(products, clock).execute(
        CreateProductInput(name="Mouse", description=None, price=Decimal("25.00"), available_stock=2),
        actor_role=UserRole.ADMIN,
    )

    alice_id = uuid4()
    bob_id = uuid4()

    with pytest.raises(ForbiddenRoleError):
        CreateOrderUseCase(orders, clock).execute(customer_id=alice_id, actor_role=UserRole.ADMIN)

    order = CreateOrderUseCase(orders, clock).execute(
        customer_id=alice_id, actor_role=UserRole.CUSTOMER
    )
    assert isinstance(order.id, UUID)
    assert order.status == OrderStatus.PENDING
    assert order.total == Decimal("0.00")

    # RN-02: cannot confirm empty order
    with pytest.raises(EmptyOrderError):
        ConfirmOrderUseCase(uow).execute(
            order_id=order.id, actor_id=alice_id, actor_role=UserRole.CUSTOMER
        )

    add_item = AddOrderItemUseCase(orders, products)
    # RN-01: quantity <= 0 rejected
    with pytest.raises(InvalidQuantityError):
        add_item.execute(
            AddOrderItemInput(order_id=order.id, product_id=p1.id, quantity=0),
            actor_id=alice_id,
            actor_role=UserRole.CUSTOMER,
        )

    # Add p1 (qty 3) and p2 (qty 5 -> exceeds stock 2)
    add_item.execute(
        AddOrderItemInput(order_id=order.id, product_id=p1.id, quantity=3),
        actor_id=alice_id,
        actor_role=UserRole.CUSTOMER,
    )
    updated = add_item.execute(
        AddOrderItemInput(order_id=order.id, product_id=p2.id, quantity=5),
        actor_id=alice_id,
        actor_role=UserRole.CUSTOMER,
    )
    assert updated.total == Decimal("275.00")

    # RN-03 + atomic rollback: fails because p2 only has 2 in stock; p1 must stay 10!
    with pytest.raises(InsufficientStockError):
        ConfirmOrderUseCase(uow).execute(
            order_id=order.id, actor_id=alice_id, actor_role=UserRole.CUSTOMER
        )
    assert products.get_by_id(p1.id).available_stock == 10
    assert orders.get_by_id(order.id).status == OrderStatus.PENDING

    # Restock p2 to 5 and confirm successfully (RN-04)
    p2_entity = products.get_by_id(p2.id)
    p2_entity.update_stock(5)
    products.update(p2_entity)

    confirmed = ConfirmOrderUseCase(uow).execute(
        order_id=order.id, actor_id=alice_id, actor_role=UserRole.CUSTOMER
    )
    assert confirmed.status == OrderStatus.CONFIRMED
    assert products.get_by_id(p1.id).available_stock == 7
    assert products.get_by_id(p2.id).available_stock == 0

    # RN-05: cannot re-confirm or add items to confirmed order
    with pytest.raises(OrderAlreadyConfirmedError):
        ConfirmOrderUseCase(uow).execute(
            order_id=order.id, actor_id=alice_id, actor_role=UserRole.CUSTOMER
        )
    with pytest.raises(OrderAlreadyConfirmedError):
        add_item.execute(
            AddOrderItemInput(order_id=order.id, product_id=p1.id, quantity=1),
            actor_id=alice_id,
            actor_role=UserRole.CUSTOMER,
        )

    # RN-07: Bob cannot access or modify Alice's order; ADMIN can read it
    with pytest.raises(OrderOwnershipError):
        GetOrderUseCase(orders).execute(
            order_id=order.id, actor_id=bob_id, actor_role=UserRole.CUSTOMER
        )
    assert (
        GetOrderUseCase(orders).execute(
            order_id=order.id, actor_id=uuid4(), actor_role=UserRole.ADMIN
        ).id
        == order.id
    )
    assert len(ListOrdersUseCase(orders).execute(actor_id=bob_id, actor_role=UserRole.CUSTOMER)) == 0
    assert len(ListOrdersUseCase(orders).execute(actor_id=uuid4(), actor_role=UserRole.ADMIN)) == 1
