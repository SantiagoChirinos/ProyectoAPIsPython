from collections.abc import Callable

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer

from app.application.dtos.auth_dtos import AuthenticatedUser
from app.domain.enums import UserRole
from app.domain.exceptions import ForbiddenRoleError, InvalidTokenError
from app.domain.ports.repositories import UserRepositoryProtocol
from app.domain.ports.security import TokenServiceProtocol
from app.infrastructure.config.dependencies import get_token_service, get_user_repository

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/token", auto_error=False)


def get_current_user(
    token: str | None = Depends(oauth2_scheme),
    token_service: TokenServiceProtocol = Depends(get_token_service),
    user_repository: UserRepositoryProtocol = Depends(get_user_repository),
) -> AuthenticatedUser:
    """Authenticate request via Bearer JWT and return current user identity."""
    if not token:
        raise InvalidTokenError("Missing authentication token.")
    payload = token_service.decode_access_token(token)
    user = user_repository.get_by_id(payload.user_id)
    if user is None:
        raise InvalidTokenError("Authenticated user no longer exists.")
    return AuthenticatedUser(
        id=user.id,
        email=user.email,
        role=user.role,
        created_at=user.created_at,
    )


def require_roles(*allowed_roles: UserRole) -> Callable[[AuthenticatedUser], AuthenticatedUser]:
    """Authorize an authenticated user against allowed roles."""

    def _checker(
        current_user: AuthenticatedUser = Depends(get_current_user),
    ) -> AuthenticatedUser:
        if current_user.role not in allowed_roles:
            raise ForbiddenRoleError("Insufficient permissions for this operation.")
        return current_user

    return _checker
