from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlmodel import Session

from app.application.use_cases.auth.ensure_initial_admin import EnsureInitialAdminUseCase
from app.infrastructure.config.database import get_engine
from app.infrastructure.config.settings import get_settings
from app.infrastructure.http.exception_handlers import register_exception_handlers
from app.infrastructure.http.routers.auth import router as auth_router
from app.infrastructure.http.routers.health import router as health_router
from app.infrastructure.http.routers.orders import router as orders_router
from app.infrastructure.http.routers.products import router as products_router
from app.infrastructure.persistence.repositories.user_repository import SqlModelUserRepository
from app.infrastructure.security.clock import SystemUtcClock
from app.infrastructure.security.password_hasher import Argon2PasswordHasher


def _bootstrap_initial_admin() -> None:
    settings = get_settings()
    with Session(get_engine()) as session:
        use_case = EnsureInitialAdminUseCase(
            user_repository=SqlModelUserRepository(session=session),
            password_hasher=Argon2PasswordHasher(),
            clock=SystemUtcClock(),
        )
        use_case.execute(
            email=settings.initial_admin_email,
            password=settings.initial_admin_password,
        )


def create_app(*, init_admin_on_startup: bool = True) -> FastAPI:
    """Create and configure the FastAPI application."""
    settings = get_settings()

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        if init_admin_on_startup:
            _bootstrap_initial_admin()
        yield

    application = FastAPI(title=settings.app_name, lifespan=lifespan)
    register_exception_handlers(application)
    application.include_router(health_router)
    application.include_router(auth_router)
    application.include_router(products_router)
    application.include_router(orders_router)
    return application


app = create_app()
