from datetime import datetime, timezone
from uuid import uuid4

from fastapi.testclient import TestClient

from app.domain.entities.user import User
from app.domain.enums import UserRole
from app.infrastructure.config.dependencies import get_product_repository, get_user_repository
from app.infrastructure.security.password_hasher import Argon2PasswordHasher
from app.main import create_app
from tests.fakes.in_memory_auth import InMemoryUserRepository
from tests.fakes.in_memory_products import InMemoryProductRepository


def _build_client_with_tokens() -> tuple[TestClient, dict[str, str], dict[str, str]]:
    user_repo = InMemoryUserRepository()
    product_repo = InMemoryProductRepository()
    hasher = Argon2PasswordHasher()
    now = datetime.now(timezone.utc)

    user_repo.save(
        User(
            id=uuid4(),
            email="admin@example.com",
            password_hash=hasher.hash("adminpass123"),
            role=UserRole.ADMIN,
            created_at=now,
        )
    )
    user_repo.save(
        User(
            id=uuid4(),
            email="customer@example.com",
            password_hash=hasher.hash("customerpass123"),
            role=UserRole.CUSTOMER,
            created_at=now,
        )
    )

    app = create_app(init_admin_on_startup=False)
    app.dependency_overrides[get_user_repository] = lambda: user_repo
    app.dependency_overrides[get_product_repository] = lambda: product_repo
    client = TestClient(app)

    admin_tok = client.post(
        "/auth/token", data={"username": "admin@example.com", "password": "adminpass123"}
    ).json()["access_token"]
    cust_tok = client.post(
        "/auth/token", data={"username": "customer@example.com", "password": "customerpass123"}
    ).json()["access_token"]

    return (
        client,
        {"Authorization": f"Bearer {admin_tok}"},
        {"Authorization": f"Bearer {cust_tok}"},
    )


def test_products_crud_and_role_permissions() -> None:
    client, admin_headers, customer_headers = _build_client_with_tokens()

    # Unauthenticated rejected
    assert client.post("/products", json={"name": "X", "price": "10.00", "available_stock": 1}).status_code == 401
    assert client.get("/products").status_code == 401

    # CUSTOMER cannot create product (RN-08)
    assert (
        client.post(
            "/products",
            headers=customer_headers,
            json={"name": "Blocked", "price": "10.00", "available_stock": 1},
        ).status_code
        == 403
    )

    # ADMIN creates product
    res = client.post(
        "/products",
        headers=admin_headers,
        json={"name": "Desk Lamp", "description": "LED", "price": "39.99", "available_stock": 15},
    )
    assert res.status_code == 201
    created = res.json()
    product_id = created["id"]
    assert created["name"] == "Desk Lamp"
    assert created["available_stock"] == 15

    # Invalid payload rejected
    assert (
        client.post(
            "/products",
            headers=admin_headers,
            json={"name": "Bad", "price": "0", "available_stock": 1},
        ).status_code
        == 422
    )

    # Both ADMIN and CUSTOMER can list and get product
    assert len(client.get("/products", headers=customer_headers).json()) == 1
    assert client.get(f"/products/{product_id}", headers=customer_headers).status_code == 200
    assert client.get(f"/products/{uuid4()}", headers=admin_headers).status_code == 404

    # Stock endpoints: ADMIN allowed, CUSTOMER forbidden
    assert client.get(f"/products/{product_id}/stock", headers=customer_headers).status_code == 403
    assert (
        client.patch(
            f"/products/{product_id}/stock",
            headers=customer_headers,
            json={"available_stock": 99},
        ).status_code
        == 403
    )

    stock_res = client.get(f"/products/{product_id}/stock", headers=admin_headers)
    assert stock_res.status_code == 200
    assert stock_res.json()["available_stock"] == 15
    assert stock_res.json()["in_stock"] is True

    patch_res = client.patch(
        f"/products/{product_id}/stock",
        headers=admin_headers,
        json={"available_stock": 30},
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["available_stock"] == 30
