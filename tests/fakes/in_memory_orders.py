from copy import deepcopy
from types import TracebackType
from typing import Self
from uuid import UUID

from app.domain.entities.order import Order
from app.domain.exceptions import OrderNotFoundError
from tests.fakes.in_memory_auth import InMemoryUserRepository
from tests.fakes.in_memory_products import InMemoryProductRepository


class InMemoryOrderRepository:
    """In-memory fake implementing OrderRepositoryProtocol."""

    def __init__(self) -> None:
        self._orders: dict[UUID, Order] = {}
        # Pedidos leídos con bloqueo (`for_update=True`), para verificar el uso de FOR UPDATE.
        self.locked_reads: list[UUID] = []

    def get_by_id(self, order_id: UUID, *, for_update: bool = False) -> Order | None:
        if for_update:
            self.locked_reads.append(order_id)
        order = self._orders.get(order_id)
        return deepcopy(order) if order is not None else None

    def list_all(self) -> list[Order]:
        return [deepcopy(order) for order in self._orders.values()]

    def list_by_customer(self, customer_id: UUID) -> list[Order]:
        return [
            deepcopy(order)
            for order in self._orders.values()
            if order.customer_id == customer_id
        ]

    def save(self, order: Order) -> Order:
        stored = deepcopy(order)
        self._orders[stored.id] = stored
        return deepcopy(stored)

    def update(self, order: Order) -> Order:
        if order.id not in self._orders:
            raise OrderNotFoundError(f"Order not found: {order.id}")
        stored = deepcopy(order)
        self._orders[stored.id] = stored
        return deepcopy(stored)


class InMemoryUnitOfWork:
    """In-memory UnitOfWorkProtocol with snapshot-based rollback."""

    def __init__(
        self,
        users: InMemoryUserRepository,
        products: InMemoryProductRepository,
        orders: InMemoryOrderRepository,
    ) -> None:
        self.users = users
        self.products = products
        self.orders = orders
        self._committed = False
        self.commits = 0
        self._products_snapshot: dict = {}
        self._orders_snapshot: dict = {}

    def __enter__(self) -> Self:
        self._committed = False
        self._products_snapshot = deepcopy(self.products._products)
        self._orders_snapshot = deepcopy(self.orders._orders)
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        if exc_type is not None or not self._committed:
            self.rollback()

    def commit(self) -> None:
        self._committed = True
        self.commits += 1

    def rollback(self) -> None:
        self.products._products = deepcopy(self._products_snapshot)
        self.orders._orders = deepcopy(self._orders_snapshot)
