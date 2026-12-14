"""Concurrencia al agregar ítems sobre PostgreSQL real (H-08, H-09).

Se omiten automáticamente si PostgreSQL no está disponible.
"""
import threading
import time
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID, uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.exc import OperationalError
from sqlmodel import Session

from app.application.dtos.order_dtos import AddOrderItemInput
from app.application.use_cases.orders.add_order_item import AddOrderItemUseCase
from app.domain.entities.order import Order
from app.domain.entities.product import Product
from app.domain.entities.user import User
from app.domain.enums import UserRole
from app.domain.exceptions import ConcurrentModificationError
from app.infrastructure.config.database import get_engine
from app.infrastructure.persistence.models import OrderModel, ProductModel, UserModel
from app.infrastructure.persistence.repositories.order_repository import SqlModelOrderRepository
from app.infrastructure.persistence.repositories.product_repository import SqlModelProductRepository
from app.infrastructure.persistence.repositories.user_repository import SqlModelUserRepository
from app.infrastructure.persistence.unit_of_work import SqlModelUnitOfWork


def _postgres_is_reachable() -> bool:
    try:
        with Session(get_engine()) as session:
            session.exec(text("SELECT 1"))
        return True
    except OperationalError:
        return False


pytestmark = pytest.mark.skipif(
    not _postgres_is_reachable(), reason="PostgreSQL not reachable in this env"
)


@dataclass
class Seed:
    customer_id: UUID
    product_id: UUID
    order_id: UUID


@pytest.fixture
def seed() -> Iterator[Seed]:
    """Cliente, producto y pedido vacío; se eliminan al terminar la prueba."""
    data = Seed(customer_id=uuid4(), product_id=uuid4(), order_id=uuid4())
    now = datetime.now(timezone.utc)
    engine = get_engine()
    with Session(engine) as session:
        SqlModelUserRepository(session).save(
            User(
                id=data.customer_id,
                email=f"pg_add_item_{uuid4().hex}@example.com",
                password_hash="hashed_secret",
                role=UserRole.CUSTOMER,
                created_at=now,
            )
        )
        SqlModelProductRepository(session).save(
            Product(
                id=data.product_id,
                name="PG Add Item",
                description=None,
                price=Decimal("15.00"),
                available_stock=10,
                created_at=now,
            )
        )
        SqlModelOrderRepository(session).save(
            Order(id=data.order_id, customer_id=data.customer_id, created_at=now)
        )

    yield data

    with Session(engine) as cleanup:
        order = cleanup.get(OrderModel, data.order_id)
        if order:
            cleanup.delete(order)
            cleanup.commit()
        product = cleanup.get(ProductModel, data.product_id)
        if product:
            cleanup.delete(product)
        user = cleanup.get(UserModel, data.customer_id)
        if user:
            cleanup.delete(user)
        cleanup.commit()


def test_add_item_use_case_persists_item_through_unit_of_work(seed: Seed) -> None:
    engine = get_engine()
    uow = SqlModelUnitOfWork(session_factory=lambda: Session(engine))

    AddOrderItemUseCase(uow).execute(
        AddOrderItemInput(order_id=seed.order_id, product_id=seed.product_id, quantity=2),
        actor_id=seed.customer_id,
        actor_role=UserRole.CUSTOMER,
    )

    with Session(engine) as verify:
        order = SqlModelOrderRepository(verify).get_by_id(seed.order_id)
        assert order is not None
        assert [(item.product_id, item.quantity) for item in order.items] == [
            (seed.product_id, 2)
        ]
        assert order.total == Decimal("30.00")


def test_stale_duplicate_item_insert_raises_concurrent_modification(seed: Seed) -> None:
    """Simula dos peticiones que leyeron el pedido vacío y agregan el mismo producto.

    La segunda choca con `uq_order_items_order_product`; el repositorio traduce el
    `IntegrityError` a `ConcurrentModificationError` (409) en lugar de un 500.
    """
    engine = get_engine()
    with Session(engine) as stale_session, Session(engine) as winner_session:
        stale_repo = SqlModelOrderRepository(stale_session, auto_commit=False)
        stale_order = stale_repo.get_by_id(seed.order_id)
        assert stale_order is not None and stale_order.items == []

        winner_repo = SqlModelOrderRepository(winner_session)
        winner_order = winner_repo.get_by_id(seed.order_id)
        assert winner_order is not None
        winner_order.add_item(seed.product_id, 1, Decimal("15.00"))
        winner_repo.update(winner_order)

        stale_order.add_item(seed.product_id, 1, Decimal("15.00"))
        with pytest.raises(ConcurrentModificationError):
            stale_repo.update(stale_order)
        stale_session.rollback()

    with Session(engine) as verify:
        order = SqlModelOrderRepository(verify).get_by_id(seed.order_id)
        assert order is not None
        assert [item.quantity for item in order.items] == [1]


def test_concurrent_add_item_waits_for_the_order_lock_and_accumulates(seed: Seed) -> None:
    """H-08/H-09: con FOR UPDATE, dos agregados simultáneos del mismo producto se serializan.

    La transacción A bloquea el pedido y tarda en confirmar; la petición B espera el
    bloqueo, luego lee el ítem que A ya guardó y suma la cantidad (sin 409 ni 500).
    """
    engine = get_engine()
    locked = threading.Event()
    errors: list[BaseException] = []

    def slow_transaction() -> None:
        try:
            uow = SqlModelUnitOfWork(session_factory=lambda: Session(engine))
            with uow:
                order = uow.orders.get_by_id(seed.order_id, for_update=True)
                assert order is not None
                locked.set()
                time.sleep(0.5)
                order.add_item(seed.product_id, 1, Decimal("15.00"))
                uow.orders.update(order)
                uow.commit()
        except BaseException as exc:  # noqa: BLE001 - se reporta en el hilo principal
            errors.append(exc)
            locked.set()

    worker = threading.Thread(target=slow_transaction)
    worker.start()
    assert locked.wait(timeout=5)

    started = time.monotonic()
    result = AddOrderItemUseCase(SqlModelUnitOfWork(session_factory=lambda: Session(engine))).execute(
        AddOrderItemInput(order_id=seed.order_id, product_id=seed.product_id, quantity=1),
        actor_id=seed.customer_id,
        actor_role=UserRole.CUSTOMER,
    )
    waited = time.monotonic() - started
    worker.join(timeout=5)

    assert errors == []
    assert waited >= 0.3  # B esperó a que A liberara el bloqueo
    assert [(item.product_id, item.quantity) for item in result.items] == [(seed.product_id, 2)]
    assert result.total == Decimal("30.00")
