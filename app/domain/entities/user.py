import re
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from app.domain.enums import UserRole
from app.domain.exceptions import InvalidUserDataError

_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@dataclass
class User:
    """Pure domain entity representing an application user."""

    id: UUID
    email: str
    password_hash: str
    role: UserRole
    created_at: datetime

    def __post_init__(self) -> None:
        normalized = self.email.strip().lower()
        if not normalized or not _EMAIL_PATTERN.match(normalized):
            raise InvalidUserDataError("Invalid email address.")
        if not self.password_hash or not self.password_hash.strip():
            raise InvalidUserDataError("Password hash cannot be empty.")
        self.email = normalized
