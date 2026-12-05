from typing import Protocol, runtime_checkable
from uuid import UUID

from app.domain.entities.user import User


@runtime_checkable
class UserRepositoryProtocol(Protocol):
    """Port for user persistence operations."""

    def get_by_id(self, user_id: UUID) -> User | None: ...

    def get_by_email(self, email: str) -> User | None: ...

    def save(self, user: User) -> User: ...

from app.domain.entities.product import Product


@runtime_checkable
class ProductRepositoryProtocol(Protocol):
    """Port for product persistence operations."""

    def get_by_id(self, product_id: UUID, *, for_update: bool = False) -> Product | None: ...

    def list_all(self) -> list[Product]: ...

    def save(self, product: Product) -> Product: ...

    def update(self, product: Product) -> Product: ...

from app.domain.entities.order import Order


@runtime_checkable
class OrderRepositoryProtocol(Protocol):
    """Port for order persistence operations."""

    def get_by_id(self, order_id: UUID, *, for_update: bool = False) -> Order | None: ...

    def list_all(self) -> list[Order]: ...

    def list_by_customer(self, customer_id: UUID) -> list[Order]: ...

    def save(self, order: Order) -> Order: ...

    def update(self, order: Order) -> Order: ...
