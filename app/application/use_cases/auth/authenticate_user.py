from app.application.dtos.auth_dtos import AuthenticateUserInput, TokenOutput
from app.domain.exceptions import InvalidCredentialsError
from app.domain.ports.repositories import UserRepositoryProtocol
from app.domain.ports.security import PasswordHasherProtocol, TokenServiceProtocol


class AuthenticateUserUseCase:
    """Authenticate a user by email and password and issue a JWT."""

    def __init__(
        self,
        user_repository: UserRepositoryProtocol,
        password_hasher: PasswordHasherProtocol,
        token_service: TokenServiceProtocol,
    ) -> None:
        self._user_repository = user_repository
        self._password_hasher = password_hasher
        self._token_service = token_service

    def execute(self, data: AuthenticateUserInput) -> TokenOutput:
        normalized_email = data.email.strip().lower()
        user = self._user_repository.get_by_email(normalized_email)
        if user is None or not self._password_hasher.verify(data.password, user.password_hash):
            raise InvalidCredentialsError("Invalid email or password.")

        token = self._token_service.create_access_token(user_id=user.id, role=user.role)
        return TokenOutput(access_token=token)
