"""Los modelos SQLModel declaran las mismas restricciones CHECK que la migración 0004."""
from sqlalchemy import CheckConstraint

from app.domain.enums import OrderStatus, UserRole
from app.infrastructure.persistence.models import OrderModel, UserModel


def _check_constraints(model) -> dict[str, str]:
    return {
        c.name: str(c.sqltext)
        for c in model.__table__.constraints
        if isinstance(c, CheckConstraint)
    }


def test_order_model_restricts_status_to_domain_values() -> None:
    checks = _check_constraints(OrderModel)

    assert "ck_orders_status_valid" in checks
    for status in OrderStatus:
        assert f"'{status.value}'" in checks["ck_orders_status_valid"]


def test_user_model_restricts_role_to_domain_values() -> None:
    checks = _check_constraints(UserModel)

    assert "ck_users_role_valid" in checks
    for role in UserRole:
        assert f"'{role.value}'" in checks["ck_users_role_valid"]
