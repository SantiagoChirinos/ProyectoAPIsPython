from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm

from app.application.dtos.auth_dtos import (
    AuthenticateUserInput,
    AuthenticatedUser,
    RegisterCustomerInput,
)
from app.application.use_cases.auth.authenticate_user import AuthenticateUserUseCase
from app.application.use_cases.auth.register_customer import RegisterCustomerUseCase
from app.infrastructure.config.dependencies import (
    get_authenticate_user_use_case,
    get_register_customer_use_case,
)
from app.infrastructure.http.auth_dependencies import get_current_user
from app.infrastructure.http.schemas.auth import RegisterRequest, TokenResponse, UserResponse

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register_customer(
    payload: RegisterRequest,
    use_case: RegisterCustomerUseCase = Depends(get_register_customer_use_case),
) -> UserResponse:
    """Public registration endpoint that exclusively creates CUSTOMER accounts."""
    output = use_case.execute(
        RegisterCustomerInput(email=payload.email, password=payload.password)
    )
    return UserResponse(
        id=output.id,
        email=output.email,
        role=output.role,
        created_at=output.created_at,
    )


@router.post("/token", response_model=TokenResponse)
def login_for_access_token(
    form_data: OAuth2PasswordRequestForm = Depends(),
    use_case: AuthenticateUserUseCase = Depends(get_authenticate_user_use_case),
) -> TokenResponse:
    """OAuth2 Password Flow endpoint returning a signed JWT access token."""
    output = use_case.execute(
        AuthenticateUserInput(email=form_data.username, password=form_data.password)
    )
    return TokenResponse(access_token=output.access_token, token_type=output.token_type)


@router.get("/me", response_model=UserResponse)
def read_current_user(
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> UserResponse:
    """Return the authenticated user's profile."""
    return UserResponse(
        id=current_user.id,
        email=current_user.email,
        role=current_user.role,
        created_at=current_user.created_at,
    )
