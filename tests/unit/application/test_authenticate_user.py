from uuid import uuid4

import pytest

from app.application.dtos.auth_dtos import AuthenticateUserInput
from app.application.use_cases.auth.authenticate_user import AuthenticateUserUseCase
from app.domain.entities.user import User
from app.domain.enums import UserRole
from app.domain.exceptions import InvalidCredentialsError
from tests.fakes.in_memory_auth import (
    FakePasswordHasher,
    FakeTokenService,
    FixedClock,
    InMemoryUserRepository,
)


def test_authenticate_user_returns_bearer_token_for_valid_credentials() -> None:
    repo = InMemoryUserRepository()
    hasher = FakePasswordHasher()
    token_service = FakeTokenService()
    user_id = uuid4()
    repo.save(
        User(
            id=user_id,
            email="user@example.com",
            password_hash=hasher.hash("mypassword"),
            role=UserRole.CUSTOMER,
            created_at=FixedClock().now_utc(),
        )
    )
    use_case = AuthenticateUserUseCase(
        user_repository=repo, password_hasher=hasher, token_service=token_service
    )

    output = use_case.execute(AuthenticateUserInput(email="USER@example.com", password="mypassword"))

    assert output.token_type == "bearer"
    payload = token_service.decode_access_token(output.access_token)
    assert payload.user_id == user_id
    assert payload.role == UserRole.CUSTOMER


def test_authenticate_user_rejects_wrong_password() -> None:
    repo = InMemoryUserRepository()
    hasher = FakePasswordHasher()
    repo.save(
        User(
            id=uuid4(),
            email="user@example.com",
            password_hash=hasher.hash("correctpassword"),
            role=UserRole.ADMIN,
            created_at=FixedClock().now_utc(),
        )
    )
    use_case = AuthenticateUserUseCase(
        user_repository=repo, password_hasher=hasher, token_service=FakeTokenService()
    )

    with pytest.raises(InvalidCredentialsError):
        use_case.execute(AuthenticateUserInput(email="user@example.com", password="wrongpassword"))


def test_authenticate_user_rejects_unknown_email() -> None:
    use_case = AuthenticateUserUseCase(
        user_repository=InMemoryUserRepository(),
        password_hasher=FakePasswordHasher(),
        token_service=FakeTokenService(),
    )

    with pytest.raises(InvalidCredentialsError):
        use_case.execute(AuthenticateUserInput(email="missing@example.com", password="anypassword"))
