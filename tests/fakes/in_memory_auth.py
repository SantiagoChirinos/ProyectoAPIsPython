from datetime import datetime, timezone
from uuid import UUID

from app.domain.entities.user import User
from app.domain.enums import UserRole
from app.domain.exceptions import DuplicateEmailError, InvalidTokenError
from app.domain.ports.security import TokenPayload


class InMemoryUserRepository:
    """In-memory fake implementing UserRepositoryProtocol."""

    def __init__(self) -> None:
        self._users: dict[UUID, User] = {}

    def get_by_id(self, user_id: UUID) -> User | None:
        return self._users.get(user_id)

    def get_by_email(self, email: str) -> User | None:
        normalized = email.strip().lower()
        for user in self._users.values():
            if user.email == normalized:
                return user
        return None

    def save(self, user: User) -> User:
        if self.get_by_email(user.email) is not None:
            raise DuplicateEmailError(f"Email already registered: {user.email}")
        self._users[user.id] = user
        return user


class FakePasswordHasher:
    """Deterministic fake implementing PasswordHasherProtocol."""

    def hash(self, plain_password: str) -> str:
        return f"hashed::{plain_password}"

    def verify(self, plain_password: str, hashed_password: str) -> bool:
        return hashed_password == f"hashed::{plain_password}"


class FakeTokenService:
    """Deterministic fake implementing TokenServiceProtocol."""

    def create_access_token(self, user_id: UUID, role: UserRole) -> str:
        return f"token::{user_id}::{role.value}"

    def decode_access_token(self, token: str) -> TokenPayload:
        parts = token.split("::")
        if len(parts) != 3 or parts[0] != "token":
            raise InvalidTokenError("Invalid token")
        try:
            user_id = UUID(parts[1])
            role = UserRole(parts[2])
        except ValueError as exc:
            raise InvalidTokenError("Invalid token payload") from exc
        return TokenPayload(user_id=user_id, role=role)


class FixedClock:
    """Deterministic clock implementing ClockProtocol."""

    def __init__(self, fixed_now: datetime | None = None) -> None:
        self._now = fixed_now or datetime(2026, 12, 5, 12, 0, 0, tzinfo=timezone.utc)

    def now_utc(self) -> datetime:
        return self._now
