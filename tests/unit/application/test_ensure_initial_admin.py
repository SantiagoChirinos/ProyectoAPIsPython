from datetime import datetime, timezone
from uuid import uuid4

import pytest

from app.application.use_cases.auth.ensure_initial_admin import EnsureInitialAdminUseCase
from app.domain.entities.user import User
from app.domain.enums import UserRole
from app.domain.exceptions import InvalidUserDataError
from tests.fakes.in_memory_auth import FakePasswordHasher, FixedClock, InMemoryUserRepository


def test_ensure_initial_admin_creates_admin_when_missing_and_is_idempotent() -> None:
    repo = InMemoryUserRepository()
    hasher = FakePasswordHasher()
    clock = FixedClock()
    use_case = EnsureInitialAdminUseCase(user_repository=repo, password_hasher=hasher, clock=clock)

    first = use_case.execute(email="Admin@Example.com", password="adminpassword")
    second = use_case.execute(email="admin@example.com", password="adminpassword")

    assert first.id == second.id
    assert first.role == UserRole.ADMIN
    assert first.email == "admin@example.com"
    assert len(repo._users) == 1


def test_ensure_initial_admin_fails_if_email_belongs_to_a_customer() -> None:
    """H-13: no se reporta como ADMIN a un usuario que en realidad es CUSTOMER."""
    repo = InMemoryUserRepository()
    repo.save(
        User(
            id=uuid4(),
            email="admin@example.com",
            password_hash="hash",
            role=UserRole.CUSTOMER,
            created_at=datetime.now(timezone.utc),
        )
    )
    use_case = EnsureInitialAdminUseCase(
        user_repository=repo, password_hasher=FakePasswordHasher(), clock=FixedClock()
    )

    with pytest.raises(InvalidUserDataError, match="INITIAL_ADMIN_EMAIL"):
        use_case.execute(email="admin@example.com", password="adminpassword")
