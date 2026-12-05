from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.exc import OperationalError
from sqlmodel import Session

from app.application.use_cases.orders.confirm_order import ConfirmOrderUseCase
from app.domain.entities.order import Order
from app.domain.entities.product import Product
from app.domain.entities.user import User
from app.domain.enums import OrderStatus, UserRole
from app.domain.exceptions import InsufficientStockError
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


@pytest.mark.skipif(not _postgres_is_reachable(), reason="PostgreSQL not reachable in this env")
def test_confirm_order_atomic_rollback_and_commit_on_postgres() -> None:
    user_id = uuid4()
    p1_id = uuid4()
    p2_id = uuid4()
    order_id = uuid4()
    now = datetime.now(timezone.utc)
    engine = get_engine()

    with Session(engine) as session:
        SqlModelUserRepository(session).save(
            User(
                id=user_id,
                email=f"pg_order_{uuid4().hex}@example.com",
                password_hash="hashed_secret",
                role=UserRole.CUSTOMER,
                created_at=now,
            )
        )
        prod_repo = SqlModelProductRepository(session)
        prod_repo.save(
            Product(
                id=p1_id,
                name="PG Item 1",
                description=None,
                price=Decimal("20.00"),
                available_stock=10,
                created_at=now,
            )
        )
        prod_repo.save(
            Product(
                id=p2_id,
                name="PG Item 2",
                description=None,
                price=Decimal("10.00"),
                available_stock=1,
                created_at=now,
            )
        )
        order = Order(id=order_id, customer_id=user_id, created_at=now)
        order.add_item(product_id=p1_id, quantity=3, unit_price=Decimal("20.00"))
        order.add_item(product_id=p2_id, quantity=2, unit_price=Decimal("10.00"))
        SqlModelOrderRepository(session).save(order)

    uow = SqlModelUnitOfWork(session_factory=lambda: Session(engine))
    try:
        # 1. Atomic rollback: p2 only has 1 in stock, so p1 must remain 10
        with pytest.raises(InsufficientStockError):
            ConfirmOrderUseCase(uow).execute(
                order_id=order_id, actor_id=user_id, actor_role=UserRole.CUSTOMER
            )

        with Session(engine) as verify_session:
            p1_after_fail = SqlModelProductRepository(verify_session).get_by_id(p1_id)
            order_after_fail = SqlModelOrderRepository(verify_session).get_by_id(order_id)
            assert p1_after_fail is not None and p1_after_fail.available_stock == 10
            assert order_after_fail is not None and order_after_fail.status == OrderStatus.PENDING

            # Restock p2 to 2
            p2_db = SqlModelProductRepository(verify_session).get_by_id(p2_id)
            assert p2_db is not None
            p2_db.update_stock(2)
            SqlModelProductRepository(verify_session).update(p2_db)

        # 2. Atomic commit: both stocks reduced and order CONFIRMED
        confirmed = ConfirmOrderUseCase(uow).execute(
            order_id=order_id, actor_id=user_id, actor_role=UserRole.CUSTOMER
        )
        assert confirmed.status == OrderStatus.CONFIRMED

        with Session(engine) as verify_session:
            p1_after_ok = SqlModelProductRepository(verify_session).get_by_id(p1_id)
            p2_after_ok = SqlModelProductRepository(verify_session).get_by_id(p2_id)
            assert p1_after_ok is not None and p1_after_ok.available_stock == 7
            assert p2_after_ok is not None and p2_after_ok.available_stock == 0
    finally:
        with Session(engine) as cleanup:
            o = cleanup.get(OrderModel, order_id)
            if o:
                cleanup.delete(o)
                cleanup.commit()
            for pid in (p1_id, p2_id):
                p = cleanup.get(ProductModel, pid)
                if p:
                    cleanup.delete(p)
            u = cleanup.get(UserModel, user_id)
            if u:
                cleanup.delete(u)
            cleanup.commit()
