from datetime import timedelta
from uuid import UUID

import jwt
from jwt import PyJWTError

from app.domain.enums import UserRole
from app.domain.exceptions import InvalidTokenError
from app.domain.ports.security import ClockProtocol, TokenPayload


class JwtTokenService:
    """PyJWT token service implementing TokenServiceProtocol."""

    def __init__(
        self,
        secret_key: str,
        algorithm: str,
        expire_minutes: int,
        clock: ClockProtocol,
    ) -> None:
        self._secret_key = secret_key
        self._algorithm = algorithm
        self._expire_minutes = expire_minutes
        self._clock = clock

    def create_access_token(self, user_id: UUID, role: UserRole) -> str:
        now = self._clock.now_utc()
        exp = now + timedelta(minutes=self._expire_minutes)
        payload = {
            "sub": str(user_id),
            "role": role.value,
            "iat": int(now.timestamp()),
            "exp": int(exp.timestamp()),
        }
        return jwt.encode(payload, self._secret_key, algorithm=self._algorithm)

    def decode_access_token(self, token: str) -> TokenPayload:
        try:
            now_ts = int(self._clock.now_utc().timestamp())
            decoded = jwt.decode(
                token,
                self._secret_key,
                algorithms=[self._algorithm],
                options={"verify_exp": False},
            )
            exp_ts = decoded.get("exp")
            if not isinstance(exp_ts, (int, float)) or exp_ts < now_ts:
                raise InvalidTokenError("Access token has expired.")
            user_id = UUID(str(decoded["sub"]))
            role = UserRole(str(decoded["role"]))
        except InvalidTokenError:
            raise
        except (PyJWTError, KeyError, ValueError, TypeError) as exc:
            raise InvalidTokenError("Invalid access token.") from exc
        return TokenPayload(user_id=user_id, role=role)
