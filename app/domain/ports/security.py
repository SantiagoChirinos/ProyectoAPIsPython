from dataclasses import dataclass
from datetime import datetime
from typing import Protocol, runtime_checkable
from uuid import UUID

from app.domain.enums import UserRole


@dataclass(frozen=True)
class TokenPayload:
    """Decoded identity claims extracted from an access token."""

    user_id: UUID
    role: UserRole


@runtime_checkable
class PasswordHasherProtocol(Protocol):
    """Port for secure password hashing and verification."""

    def hash(self, plain_password: str) -> str: ...

    def verify(self, plain_password: str, hashed_password: str) -> bool: ...


@runtime_checkable
class TokenServiceProtocol(Protocol):
    """Port for generating and decoding access tokens."""

    def create_access_token(self, user_id: UUID, role: UserRole) -> str: ...

    def decode_access_token(self, token: str) -> TokenPayload: ...


@runtime_checkable
class ClockProtocol(Protocol):
    """Port for obtaining current UTC time."""

    def now_utc(self) -> datetime: ...
