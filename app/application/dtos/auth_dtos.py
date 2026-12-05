from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from app.domain.enums import UserRole


@dataclass(frozen=True)
class RegisterCustomerInput:
    """Input DTO for registering a new customer."""

    email: str
    password: str


@dataclass(frozen=True)
class UserOutput:
    """Output DTO representing a user without sensitive credentials."""

    id: UUID
    email: str
    role: UserRole
    created_at: datetime


@dataclass(frozen=True)
class AuthenticateUserInput:
    """Input DTO for authenticating a user."""

    email: str
    password: str


@dataclass(frozen=True)
class TokenOutput:
    """Output DTO containing an access token."""

    access_token: str
    token_type: str = "bearer"


@dataclass(frozen=True)
class AuthenticatedUser:
    """Authenticated user identity passed to protected operations."""

    id: UUID
    email: str
    role: UserRole
    created_at: datetime
