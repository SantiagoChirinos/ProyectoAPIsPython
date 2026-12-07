"""Fixtures compartidas por las pruebas de API (FastAPI + repositorios en memoria).

Cada prueba recibe una aplicación nueva (alcance `function`), por lo que no hay
estado compartido entre pruebas. Solo los hashes Argon2 de las contraseñas se
calculan una vez por sesión, porque son la parte costosa y no tienen estado.
"""
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from uuid import uuid4

import pytest
from fastapi import Depends
from fastapi.testclient import TestClient

from app.application.dtos.auth_dtos import AuthenticatedUser
from app.domain.entities.user import User
from app.domain.enums import UserRole
from app.infrastructure.config.dependencies import (
    get_order_repository,
    get_product_repository,
    get_unit_of_work,
    get_user_repository,
)
from app.infrastructure.http.auth_dependencies import require_roles
from app.infrastructure.security.password_hasher import Argon2PasswordHasher
from app.main import create_app
from tests.fakes.in_memory_auth import InMemoryUserRepository
from tests.fakes.in_memory_orders import InMemoryOrderRepository, InMemoryUnitOfWork
from tests.fakes.in_memory_products import InMemoryProductRepository

ADMIN_EMAIL, ADMIN_PASSWORD = "admin@example.com", "adminpass123"
ALICE_EMAIL, ALICE_PASSWORD = "alice@example.com", "alicepass123"
BOB_EMAIL, BOB_PASSWORD = "bob@example.com", "bobpass1234"

_SEED_USERS = [
    (ADMIN_EMAIL, ADMIN_PASSWORD, UserRole.ADMIN),
    (ALICE_EMAIL, ALICE_PASSWORD, UserRole.CUSTOMER),
    (BOB_EMAIL, BOB_PASSWORD, UserRole.CUSTOMER),
]

Headers = dict[str, str]


@dataclass
class ApiContext:
    """Cliente HTTP y repositorios en memoria de una prueba."""

    client: TestClient
    users: InMemoryUserRepository
    products: InMemoryProductRepository
    orders: InMemoryOrderRepository


@pytest.fixture(scope="session")
def seed_password_hashes() -> dict[str, str]:
    hasher = Argon2PasswordHasher()
    return {email: hasher.hash(password) for email, password, _ in _SEED_USERS}


@pytest.fixture
def api(seed_password_hashes: dict[str, str]) -> ApiContext:
    users = InMemoryUserRepository()
    products = InMemoryProductRepository()
    orders = InMemoryOrderRepository()
    now = datetime.now(timezone.utc)
    for email, _, role in _SEED_USERS:
        users.save(
            User(
                id=uuid4(),
                email=email,
                password_hash=seed_password_hashes[email],
                role=role,
                created_at=now,
            )
        )

    app = create_app(init_admin_on_startup=False)
    app.dependency_overrides[get_user_repository] = lambda: users
    app.dependency_overrides[get_product_repository] = lambda: products
    app.dependency_overrides[get_order_repository] = lambda: orders
    app.dependency_overrides[get_unit_of_work] = lambda: InMemoryUnitOfWork(
        users=users, products=products, orders=orders
    )

    # Rutas solo para pruebas: verifican `require_roles` de forma aislada.
    @app.get("/_test/admin-only")
    def admin_only(
        user: AuthenticatedUser = Depends(require_roles(UserRole.ADMIN)),
    ) -> dict[str, str]:
        return {"email": user.email, "role": user.role.value}

    @app.get("/_test/customer-only")
    def customer_only(
        user: AuthenticatedUser = Depends(require_roles(UserRole.CUSTOMER)),
    ) -> dict[str, str]:
        return {"email": user.email, "role": user.role.value}

    return ApiContext(client=TestClient(app), users=users, products=products, orders=orders)


@pytest.fixture
def client(api: ApiContext) -> TestClient:
    return api.client


def _login(client: TestClient, email: str, password: str) -> Headers:
    res = client.post("/auth/token", data={"username": email, "password": password})
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


@pytest.fixture
def admin_headers(client: TestClient) -> Headers:
    return _login(client, ADMIN_EMAIL, ADMIN_PASSWORD)


@pytest.fixture
def alice_headers(client: TestClient) -> Headers:
    return _login(client, ALICE_EMAIL, ALICE_PASSWORD)


@pytest.fixture
def bob_headers(client: TestClient) -> Headers:
    return _login(client, BOB_EMAIL, BOB_PASSWORD)


@pytest.fixture
def create_product(client: TestClient, admin_headers: Headers) -> Callable[..., dict]:
    """Crea un producto como ADMIN y devuelve el JSON de la respuesta."""

    def _create(name: str = "Headphones", price: str = "50.00", available_stock: int = 5) -> dict:
        res = client.post(
            "/products",
            headers=admin_headers,
            json={"name": name, "price": price, "available_stock": available_stock},
        )
        assert res.status_code == 201, res.text
        return res.json()

    return _create


@pytest.fixture
def create_order(client: TestClient) -> Callable[[Headers], str]:
    """Crea un pedido vacío para el cliente autenticado y devuelve su id."""

    def _create(headers: Headers) -> str:
        res = client.post("/orders", headers=headers)
        assert res.status_code == 201, res.text
        return res.json()["id"]

    return _create
