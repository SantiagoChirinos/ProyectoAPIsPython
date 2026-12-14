from uuid import uuid4

from app.application.dtos.auth_dtos import UserOutput
from app.domain.entities.user import User
from app.domain.enums import UserRole
from app.domain.exceptions import InvalidUserDataError
from app.domain.ports.repositories import UserRepositoryProtocol
from app.domain.ports.security import ClockProtocol, PasswordHasherProtocol


class EnsureInitialAdminUseCase:
    """Ensure the initial ADMIN user exists without creating duplicates."""

    def __init__(
        self,
        user_repository: UserRepositoryProtocol,
        password_hasher: PasswordHasherProtocol,
        clock: ClockProtocol,
    ) -> None:
        self._user_repository = user_repository
        self._password_hasher = password_hasher
        self._clock = clock

    def execute(self, email: str, password: str) -> UserOutput:
        normalized_email = email.strip().lower()
        existing = self._user_repository.get_by_email(normalized_email)
        if existing is not None:
            if existing.role != UserRole.ADMIN:
                raise InvalidUserDataError(
                    f"INITIAL_ADMIN_EMAIL '{normalized_email}' belongs to a "
                    f"{existing.role.value} user; configure a different email."
                )
            return UserOutput(
                id=existing.id,
                email=existing.email,
                role=existing.role,
                created_at=existing.created_at,
            )

        admin = User(
            id=uuid4(),
            email=normalized_email,
            password_hash=self._password_hasher.hash(password),
            role=UserRole.ADMIN,
            created_at=self._clock.now_utc(),
        )
        saved = self._user_repository.save(admin)
        return UserOutput(
            id=saved.id,
            email=saved.email,
            role=saved.role,
            created_at=saved.created_at,
        )
