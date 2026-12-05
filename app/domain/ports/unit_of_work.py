from types import TracebackType
from typing import Protocol, Self, runtime_checkable

from app.domain.ports.repositories import (
    OrderRepositoryProtocol,
    ProductRepositoryProtocol,
    UserRepositoryProtocol,
)


@runtime_checkable
class UnitOfWorkProtocol(Protocol):
    """Port for atomic transactional boundaries across repositories."""

    users: UserRepositoryProtocol
    products: ProductRepositoryProtocol
    orders: OrderRepositoryProtocol

    def __enter__(self) -> Self: ...

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None: ...

    def commit(self) -> None: ...

    def rollback(self) -> None: ...
