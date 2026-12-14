from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.domain.exceptions import (
    ConcurrentModificationError,
    DuplicateEmailError,
    EmptyOrderError,
    ForbiddenRoleError,
    InsufficientStockError,
    InvalidCredentialsError,
    InvalidProductDataError,
    InvalidQuantityError,
    InvalidTokenError,
    InvalidUserDataError,
    OrderAlreadyConfirmedError,
    OrderNotFoundError,
    OrderOwnershipError,
    ProductNotFoundError,
)


def register_exception_handlers(app: FastAPI) -> None:
    """Register global domain-to-HTTP exception handlers."""

    @app.exception_handler(DuplicateEmailError)
    async def duplicate_email_handler(_: Request, exc: DuplicateEmailError) -> JSONResponse:
        return JSONResponse(status_code=409, content={"detail": str(exc)})

    @app.exception_handler(InvalidCredentialsError)
    async def invalid_credentials_handler(
        _: Request, exc: InvalidCredentialsError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=401,
            content={"detail": str(exc)},
            headers={"WWW-Authenticate": "Bearer"},
        )

    @app.exception_handler(InvalidTokenError)
    async def invalid_token_handler(_: Request, exc: InvalidTokenError) -> JSONResponse:
        return JSONResponse(
            status_code=401,
            content={"detail": str(exc)},
            headers={"WWW-Authenticate": "Bearer"},
        )

    @app.exception_handler(ForbiddenRoleError)
    async def forbidden_role_handler(_: Request, exc: ForbiddenRoleError) -> JSONResponse:
        return JSONResponse(status_code=403, content={"detail": str(exc)})

    @app.exception_handler(InvalidUserDataError)
    async def invalid_user_data_handler(_: Request, exc: InvalidUserDataError) -> JSONResponse:
        return JSONResponse(status_code=422, content={"detail": str(exc)})

    @app.exception_handler(InvalidProductDataError)
    async def invalid_product_data_handler(
        _: Request, exc: InvalidProductDataError
    ) -> JSONResponse:
        return JSONResponse(status_code=422, content={"detail": str(exc)})

    @app.exception_handler(ProductNotFoundError)
    async def product_not_found_handler(_: Request, exc: ProductNotFoundError) -> JSONResponse:
        return JSONResponse(status_code=404, content={"detail": str(exc)})

    @app.exception_handler(InvalidQuantityError)
    async def invalid_quantity_handler(_: Request, exc: InvalidQuantityError) -> JSONResponse:
        return JSONResponse(status_code=400, content={"detail": str(exc)})

    @app.exception_handler(InsufficientStockError)
    async def insufficient_stock_handler(
        _: Request, exc: InsufficientStockError
    ) -> JSONResponse:
        return JSONResponse(status_code=409, content={"detail": str(exc)})

    @app.exception_handler(OrderNotFoundError)
    async def order_not_found_handler(_: Request, exc: OrderNotFoundError) -> JSONResponse:
        return JSONResponse(status_code=404, content={"detail": str(exc)})

    @app.exception_handler(EmptyOrderError)
    async def empty_order_handler(_: Request, exc: EmptyOrderError) -> JSONResponse:
        return JSONResponse(status_code=400, content={"detail": str(exc)})

    @app.exception_handler(OrderAlreadyConfirmedError)
    async def order_already_confirmed_handler(
        _: Request, exc: OrderAlreadyConfirmedError
    ) -> JSONResponse:
        return JSONResponse(status_code=409, content={"detail": str(exc)})

    @app.exception_handler(OrderOwnershipError)
    async def order_ownership_handler(_: Request, exc: OrderOwnershipError) -> JSONResponse:
        return JSONResponse(status_code=403, content={"detail": str(exc)})

    @app.exception_handler(ConcurrentModificationError)
    async def concurrent_modification_handler(
        _: Request, exc: ConcurrentModificationError
    ) -> JSONResponse:
        return JSONResponse(status_code=409, content={"detail": str(exc)})
