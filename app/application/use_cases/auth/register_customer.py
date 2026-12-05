from uuid import uuid4

from app.application.dtos.auth_dtos import RegisterCustomerInput, UserOutput
from app.domain.entities.user import User
from app.domain.enums import UserRole
from app.domain.exceptions import DuplicateEmailError, InvalidUserDataError
from app.domain.ports.repositories import UserRepositoryProtocol
from app.domain.ports.security import ClockProtocol, PasswordHasherProtocol


class RegisterCustomerUseCase:
    """Register a new user with the CUSTOMER role."""

    def __init__(
        self,
        user_repository: UserRepositoryProtocol,
        password_hasher: PasswordHasherProtocol,
        clock: ClockProtocol,
    ) -> None:
        self._user_repository = user_repository
        self._password_hasher = password_hasher
        self._clock = clock

    def execute(self, data: RegisterCustomerInput) -> UserOutput:
        normalized_email = data.email.strip().lower()
        if len(data.password) < 8:
            raise InvalidUserDataError("Password must be at least 8 characters long.")

        if self._user_repository.get_by_email(normalized_email) is not None:
            raise DuplicateEmailError(f"Email already registered: {normalized_email}")

        user = User(
            id=uuid4(),
            email=normalized_email,
            password_hash=self._password_hasher.hash(data.password),
            role=UserRole.CUSTOMER,
            created_at=self._clock.now_utc(),
        )
        saved = self._user_repository.save(user)
        return UserOutput(
            id=saved.id,
            email=saved.email,
            role=saved.role,
            created_at=saved.created_at,
        )
