"""Fixtures de casos de uso: solo fakes en memoria (sin FastAPI, SQLModel ni PostgreSQL)."""
from dataclasses import dataclass

import pytest

from tests.fakes.in_memory_auth import FixedClock, InMemoryUserRepository
from tests.fakes.in_memory_orders import InMemoryOrderRepository, InMemoryUnitOfWork
from tests.fakes.in_memory_products import InMemoryProductRepository


@dataclass
class Fakes:
    users: InMemoryUserRepository
    products: InMemoryProductRepository
    orders: InMemoryOrderRepository
    clock: FixedClock
    uow: InMemoryUnitOfWork


@pytest.fixture
def fakes() -> Fakes:
    users = InMemoryUserRepository()
    products = InMemoryProductRepository()
    orders = InMemoryOrderRepository()
    return Fakes(
        users=users,
        products=products,
        orders=orders,
        clock=FixedClock(),
        uow=InMemoryUnitOfWork(users=users, products=products, orders=orders),
    )
