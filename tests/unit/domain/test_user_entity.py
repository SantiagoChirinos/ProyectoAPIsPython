from datetime import datetime, timezone
from uuid import uuid4

import pytest

from app.domain.entities.user import User
from app.domain.enums import UserRole
from app.domain.exceptions import InvalidUserDataError


def test_user_entity_normalizes_email_and_keeps_uuid() -> None:
    uid = uuid4()
    now = datetime.now(timezone.utc)
    user = User(
        id=uid,
        email="  Customer@Example.COM ",
        password_hash="hashed_secret",
        role=UserRole.CUSTOMER,
        created_at=now,
    )

    assert user.id == uid
    assert user.email == "customer@example.com"
    assert user.role == UserRole.CUSTOMER


@pytest.mark.parametrize("bad_email", ["", "   ", "not-an-email", "a@b"])
def test_user_entity_rejects_invalid_email(bad_email: str) -> None:
    with pytest.raises(InvalidUserDataError):
        User(
            id=uuid4(),
            email=bad_email,
            password_hash="hashed_secret",
            role=UserRole.CUSTOMER,
            created_at=datetime.now(timezone.utc),
        )


def test_user_entity_rejects_empty_password_hash() -> None:
    with pytest.raises(InvalidUserDataError):
        User(
            id=uuid4(),
            email="user@example.com",
            password_hash="",
            role=UserRole.CUSTOMER,
            created_at=datetime.now(timezone.utc),
        )


def test_user_roles_are_exclusively_admin_and_customer() -> None:
    assert {role.value for role in UserRole} == {"ADMIN", "CUSTOMER"}
