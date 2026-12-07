"""RF-01 (feature 06): PostgreSQL rechaza estados de pedido y perfiles de usuario fuera del dominio."""
from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlmodel import Session

from app.domain.enums import OrderStatus, UserRole
from app.infrastructure.config.database import get_engine
from app.infrastructure.persistence.models import OrderModel, UserModel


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


def _user(role: str) -> UserModel:
    return UserModel(
        id=uuid4(),
        email=f"constraint-{uuid4()}@example.com",
        password_hash="not-a-real-hash",
        role=role,
        created_at=datetime.now(timezone.utc),
    )


def _order(customer_id, status: str) -> OrderModel:
    return OrderModel(
        id=uuid4(),
        customer_id=customer_id,
        created_at=datetime.now(timezone.utc),
        status=status,
        total=Decimal("0.00"),
    )


def test_postgres_rejects_unknown_user_role() -> None:
    with Session(get_engine()) as session:
        session.add(_user("SUPERADMIN"))
        with pytest.raises(IntegrityError, match="ck_users_role_valid"):
            session.flush()
        session.rollback()


def test_postgres_rejects_unknown_order_status() -> None:
    with Session(get_engine()) as session:
        customer = _user(UserRole.CUSTOMER.value)
        session.add(customer)
        session.flush()
        session.add(_order(customer.id, "FOO"))
        with pytest.raises(IntegrityError, match="ck_orders_status_valid"):
            session.flush()
        session.rollback()


@pytest.mark.parametrize("role", [r.value for r in UserRole])
@pytest.mark.parametrize("status", [s.value for s in OrderStatus])
def test_postgres_accepts_every_domain_role_and_status(role: str, status: str) -> None:
    # Las restricciones no deben rechazar ningún valor válido del dominio.
    with Session(get_engine()) as session:
        user = _user(role)
        session.add(user)
        session.flush()
        session.add(_order(user.id, status))
        session.flush()
        session.rollback()
