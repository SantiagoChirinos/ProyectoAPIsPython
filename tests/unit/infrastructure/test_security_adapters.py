from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from app.domain.enums import UserRole
from app.domain.exceptions import InvalidTokenError
from app.domain.ports.security import ClockProtocol, PasswordHasherProtocol, TokenServiceProtocol
from app.infrastructure.security.clock import SystemUtcClock
from app.infrastructure.security.jwt_service import JwtTokenService
from app.infrastructure.security.password_hasher import Argon2PasswordHasher
from tests.fakes.in_memory_auth import FixedClock


def test_argon2_password_hasher_implements_protocol_and_verifies() -> None:
    hasher = Argon2PasswordHasher()
    assert isinstance(hasher, PasswordHasherProtocol)

    hashed = hasher.hash("super-secret-password")

    assert hashed.startswith("$argon2id$")
    assert hasher.verify("super-secret-password", hashed) is True
    assert hasher.verify("wrong-password", hashed) is False
    assert hasher.verify("super-secret-password", "corrupted-hash") is False


def test_jwt_token_service_round_trip_and_invalid_token_rejection() -> None:
    clock = FixedClock(datetime(2026, 12, 5, 12, 0, 0, tzinfo=timezone.utc))
    service = JwtTokenService(
        secret_key="test-secret-key-with-sufficient-length",
        algorithm="HS256",
        expire_minutes=60,
        clock=clock,
    )
    assert isinstance(service, TokenServiceProtocol)
    assert isinstance(SystemUtcClock(), ClockProtocol)

    uid = uuid4()
    token = service.create_access_token(user_id=uid, role=UserRole.ADMIN)
    payload = service.decode_access_token(token)

    assert payload.user_id == uid
    assert payload.role == UserRole.ADMIN

    with pytest.raises(InvalidTokenError):
        service.decode_access_token("not.a.valid.jwt")

    expired_service = JwtTokenService(
        secret_key="test-secret-key-with-sufficient-length",
        algorithm="HS256",
        expire_minutes=60,
        clock=FixedClock(datetime(2026, 12, 5, 14, 0, 0, tzinfo=timezone.utc)),
    )
    with pytest.raises(InvalidTokenError):
        expired_service.decode_access_token(token)
