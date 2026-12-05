from fastapi import Depends
from sqlmodel import Session

from app.application.use_cases.auth.authenticate_user import AuthenticateUserUseCase
from app.application.use_cases.auth.register_customer import RegisterCustomerUseCase
from app.application.use_cases.orders.add_order_item import AddOrderItemUseCase
from app.application.use_cases.orders.confirm_order import ConfirmOrderUseCase
from app.application.use_cases.orders.create_order import CreateOrderUseCase
from app.application.use_cases.orders.get_order import GetOrderUseCase
from app.application.use_cases.orders.list_orders import ListOrdersUseCase
from app.application.use_cases.products.create_product import CreateProductUseCase
from app.application.use_cases.products.get_product import GetProductUseCase
from app.application.use_cases.products.get_product_stock import GetProductStockUseCase
from app.application.use_cases.products.list_products import ListProductsUseCase
from app.application.use_cases.products.update_product_stock import UpdateProductStockUseCase
from app.domain.ports.repositories import (
    OrderRepositoryProtocol,
    ProductRepositoryProtocol,
    UserRepositoryProtocol,
)
from app.domain.ports.security import ClockProtocol, PasswordHasherProtocol, TokenServiceProtocol
from app.domain.ports.unit_of_work import UnitOfWorkProtocol
from app.infrastructure.config.database import get_engine, get_session
from app.infrastructure.config.settings import Settings, get_settings
from app.infrastructure.persistence.repositories.order_repository import SqlModelOrderRepository
from app.infrastructure.persistence.repositories.product_repository import SqlModelProductRepository
from app.infrastructure.persistence.repositories.user_repository import SqlModelUserRepository
from app.infrastructure.persistence.unit_of_work import SqlModelUnitOfWork
from app.infrastructure.security.clock import SystemUtcClock
from app.infrastructure.security.jwt_service import JwtTokenService
from app.infrastructure.security.password_hasher import Argon2PasswordHasher


def get_clock() -> ClockProtocol:
    """Provide UTC clock adapter."""
    return SystemUtcClock()


def get_password_hasher() -> PasswordHasherProtocol:
    """Provide Argon2 password hasher adapter."""
    return Argon2PasswordHasher()


def get_token_service(
    settings: Settings = Depends(get_settings),
    clock: ClockProtocol = Depends(get_clock),
) -> TokenServiceProtocol:
    """Provide PyJWT token service adapter."""
    return JwtTokenService(
        secret_key=settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
        expire_minutes=settings.jwt_access_token_expire_minutes,
        clock=clock,
    )


def get_user_repository(session: Session = Depends(get_session)) -> UserRepositoryProtocol:
    """Provide SQLModel user repository adapter."""
    return SqlModelUserRepository(session=session)


def get_register_customer_use_case(
    user_repository: UserRepositoryProtocol = Depends(get_user_repository),
    password_hasher: PasswordHasherProtocol = Depends(get_password_hasher),
    clock: ClockProtocol = Depends(get_clock),
) -> RegisterCustomerUseCase:
    """Provide RegisterCustomerUseCase."""
    return RegisterCustomerUseCase(
        user_repository=user_repository,
        password_hasher=password_hasher,
        clock=clock,
    )


def get_authenticate_user_use_case(
    user_repository: UserRepositoryProtocol = Depends(get_user_repository),
    password_hasher: PasswordHasherProtocol = Depends(get_password_hasher),
    token_service: TokenServiceProtocol = Depends(get_token_service),
) -> AuthenticateUserUseCase:
    """Provide AuthenticateUserUseCase."""
    return AuthenticateUserUseCase(
        user_repository=user_repository,
        password_hasher=password_hasher,
        token_service=token_service,
    )


def get_product_repository(
    session: Session = Depends(get_session),
) -> ProductRepositoryProtocol:
    """Provide SQLModel product repository adapter."""
    return SqlModelProductRepository(session=session)


def get_create_product_use_case(
    product_repository: ProductRepositoryProtocol = Depends(get_product_repository),
    clock: ClockProtocol = Depends(get_clock),
) -> CreateProductUseCase:
    """Provide CreateProductUseCase."""
    return CreateProductUseCase(product_repository=product_repository, clock=clock)


def get_list_products_use_case(
    product_repository: ProductRepositoryProtocol = Depends(get_product_repository),
) -> ListProductsUseCase:
    """Provide ListProductsUseCase."""
    return ListProductsUseCase(product_repository=product_repository)


def get_get_product_use_case(
    product_repository: ProductRepositoryProtocol = Depends(get_product_repository),
) -> GetProductUseCase:
    """Provide GetProductUseCase."""
    return GetProductUseCase(product_repository=product_repository)


def get_get_product_stock_use_case(
    product_repository: ProductRepositoryProtocol = Depends(get_product_repository),
) -> GetProductStockUseCase:
    """Provide GetProductStockUseCase."""
    return GetProductStockUseCase(product_repository=product_repository)


def get_update_product_stock_use_case(
    product_repository: ProductRepositoryProtocol = Depends(get_product_repository),
) -> UpdateProductStockUseCase:
    """Provide UpdateProductStockUseCase."""
    return UpdateProductStockUseCase(product_repository=product_repository)


def get_order_repository(
    session: Session = Depends(get_session),
) -> OrderRepositoryProtocol:
    """Provide SQLModel order repository adapter."""
    return SqlModelOrderRepository(session=session)


def get_unit_of_work() -> UnitOfWorkProtocol:
    """Provide SQLModel UnitOfWork adapter."""
    return SqlModelUnitOfWork(session_factory=lambda: Session(get_engine()))


def get_create_order_use_case(
    order_repository: OrderRepositoryProtocol = Depends(get_order_repository),
    clock: ClockProtocol = Depends(get_clock),
) -> CreateOrderUseCase:
    """Provide CreateOrderUseCase."""
    return CreateOrderUseCase(order_repository=order_repository, clock=clock)


def get_add_order_item_use_case(
    order_repository: OrderRepositoryProtocol = Depends(get_order_repository),
    product_repository: ProductRepositoryProtocol = Depends(get_product_repository),
) -> AddOrderItemUseCase:
    """Provide AddOrderItemUseCase."""
    return AddOrderItemUseCase(
        order_repository=order_repository,
        product_repository=product_repository,
    )


def get_confirm_order_use_case(
    uow: UnitOfWorkProtocol = Depends(get_unit_of_work),
) -> ConfirmOrderUseCase:
    """Provide ConfirmOrderUseCase."""
    return ConfirmOrderUseCase(uow=uow)


def get_get_order_use_case(
    order_repository: OrderRepositoryProtocol = Depends(get_order_repository),
) -> GetOrderUseCase:
    """Provide GetOrderUseCase."""
    return GetOrderUseCase(order_repository=order_repository)


def get_list_orders_use_case(
    order_repository: OrderRepositoryProtocol = Depends(get_order_repository),
) -> ListOrdersUseCase:
    """Provide ListOrdersUseCase."""
    return ListOrdersUseCase(order_repository=order_repository)
