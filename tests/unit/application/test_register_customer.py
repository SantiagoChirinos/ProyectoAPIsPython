from uuid import UUID

import pytest

from app.application.dtos.auth_dtos import RegisterCustomerInput
from app.application.use_cases.auth.register_customer import RegisterCustomerUseCase
from app.domain.enums import UserRole
from app.domain.exceptions import DuplicateEmailError, InvalidUserDataError
from tests.fakes.in_memory_auth import FakePasswordHasher, FixedClock, InMemoryUserRepository


def test_register_customer_creates_customer_with_uuid_and_hashed_password() -> None:
    repo = InMemoryUserRepository()
    hasher = FakePasswordHasher()
    clock = FixedClock()
    use_case = RegisterCustomerUseCase(user_repository=repo, password_hasher=hasher, clock=clock)

    output = use_case.execute(RegisterCustomerInput(email="Alice@Example.com", password="securepassword"))

    assert isinstance(output.id, UUID)
    assert output.email == "alice@example.com"
    assert output.role == UserRole.CUSTOMER
    stored = repo.get_by_id(output.id)
    assert stored is not None
    assert stored.password_hash == "hashed::securepassword"
    assert stored.password_hash != "securepassword"


def test_register_customer_rejects_duplicate_email() -> None:
    repo = InMemoryUserRepository()
    use_case = RegisterCustomerUseCase(
        user_repository=repo, password_hasher=FakePasswordHasher(), clock=FixedClock()
    )
    use_case.execute(RegisterCustomerInput(email="dup@example.com", password="securepassword"))

    with pytest.raises(DuplicateEmailError):
        use_case.execute(RegisterCustomerInput(email="DUP@example.com", password="otherpassword"))


def test_register_customer_rejects_short_password() -> None:
    use_case = RegisterCustomerUseCase(
        user_repository=InMemoryUserRepository(),
        password_hasher=FakePasswordHasher(),
        clock=FixedClock(),
    )

    with pytest.raises(InvalidUserDataError):
        use_case.execute(RegisterCustomerInput(email="short@example.com", password="123"))
