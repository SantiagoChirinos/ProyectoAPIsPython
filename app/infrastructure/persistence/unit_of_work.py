from collections.abc import Callable
from types import TracebackType
from typing import Self

from sqlmodel import Session

from app.infrastructure.persistence.repositories.order_repository import SqlModelOrderRepository
from app.infrastructure.persistence.repositories.product_repository import SqlModelProductRepository
from app.infrastructure.persistence.repositories.user_repository import SqlModelUserRepository


class SqlModelUnitOfWork:
    """SQLModel/PostgreSQL implementation of UnitOfWorkProtocol."""

    def __init__(self, session_factory: Callable[[], Session]) -> None:
        self._session_factory = session_factory
        self._session: Session | None = None
        self._committed = False

    def __enter__(self) -> Self:
        self._session = self._session_factory()
        self._committed = False
        self.users = SqlModelUserRepository(session=self._session)
        self.products = SqlModelProductRepository(session=self._session, auto_commit=False)
        self.orders = SqlModelOrderRepository(session=self._session, auto_commit=False)
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        if self._session is None:
            return
        try:
            if exc_type is not None or not self._committed:
                self.rollback()
        finally:
            self._session.close()
            self._session = None

    def commit(self) -> None:
        if self._session is not None:
            self._session.commit()
            self._committed = True

    def rollback(self) -> None:
        if self._session is not None:
            self._session.rollback()
