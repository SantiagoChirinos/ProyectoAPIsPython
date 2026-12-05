from datetime import datetime, timezone
from uuid import uuid4

from fastapi.testclient import TestClient

from app.domain.entities.user import User
from app.domain.enums import UserRole
from app.infrastructure.config.dependencies import (
    get_order_repository,
    get_product_repository,
    get_unit_of_work,
    get_user_repository,
)
from app.infrastructure.security.password_hasher import Argon2PasswordHasher
from app.main import create_app
from tests.fakes.in_memory_auth import InMemoryUserRepository
from tests.fakes.in_memory_orders import InMemoryOrderRepository, InMemoryUnitOfWork
from tests.fakes.in_memory_products import InMemoryProductRepository


def _build_orders_test_client() -> tuple[TestClient, dict[str, str], dict[str, str], dict[str, str]]:
    user_repo = InMemoryUserRepository()
    product_repo = InMemoryProductRepository()
    order_repo = InMemoryOrderRepository()
    hasher = Argon2PasswordHasher()
    now = datetime.now(timezone.utc)

    for email, pwd, role in [
        ("admin@example.com", "adminpass123", UserRole.ADMIN),
        ("alice@example.com", "alicepass123", UserRole.CUSTOMER),
        ("bob@example.com", "bobpass1234", UserRole.CUSTOMER),
    ]:
        user_repo.save(
            User(
                id=uuid4(),
                email=email,
                password_hash=hasher.hash(pwd),
                role=role,
                created_at=now,
            )
        )

    app = create_app(init_admin_on_startup=False)
    app.dependency_overrides[get_user_repository] = lambda: user_repo
    app.dependency_overrides[get_product_repository] = lambda: product_repo
    app.dependency_overrides[get_order_repository] = lambda: order_repo
    app.dependency_overrides[get_unit_of_work] = lambda: InMemoryUnitOfWork(
        users=user_repo, products=product_repo, orders=order_repo
    )
    client = TestClient(app)

    def _auth_headers(email: str, password: str) -> dict[str, str]:
        tok = client.post("/auth/token", data={"username": email, "password": password}).json()[
            "access_token"
        ]
        return {"Authorization": f"Bearer {tok}"}

    return (
        client,
        _auth_headers("admin@example.com", "adminpass123"),
        _auth_headers("alice@example.com", "alicepass123"),
        _auth_headers("bob@example.com", "bobpass1234"),
    )


def test_orders_full_lifecycle_and_business_rules() -> None:
    client, admin_h, alice_h, bob_h = _build_orders_test_client()

    # ADMIN creates product
    prod = client.post(
        "/products",
        headers=admin_h,
        json={"name": "Headphones", "price": "50.00", "available_stock": 5},
    ).json()
    pid = prod["id"]

    # ADMIN cannot create order; unauthenticated rejected
    assert client.post("/orders").status_code == 401
    assert client.post("/orders", headers=admin_h).status_code == 403

    # Alice creates order
    order_res = client.post("/orders", headers=alice_h)
    assert order_res.status_code == 201
    order_id = order_res.json()["id"]
    assert order_res.json()["status"] == "PENDING"

    # RN-02: empty confirm fails (400)
    assert client.post(f"/orders/{order_id}/confirm", headers=alice_h).status_code == 400

    # RN-01: quantity <= 0 fails (400)
    assert (
        client.post(
            f"/orders/{order_id}/items",
            headers=alice_h,
            json={"product_id": pid, "quantity": 0},
        ).status_code
        == 400
    )

    # Add 6 items (exceeds stock 5) -> RN-03 fails confirm (409)
    add_res = client.post(
        f"/orders/{order_id}/items",
        headers=alice_h,
        json={"product_id": pid, "quantity": 6},
    )
    assert add_res.status_code == 200
    assert add_res.json()["total"] == "300.00"
    assert client.post(f"/orders/{order_id}/confirm", headers=alice_h).status_code == 409
    assert client.get(f"/products/{pid}/stock", headers=admin_h).json()["available_stock"] == 5

    # Create a valid order with 3 items and confirm (RN-04, RN-06)
    order2_id = client.post("/orders", headers=alice_h).json()["id"]
    add2 = client.post(
        f"/orders/{order2_id}/items",
        headers=alice_h,
        json={"product_id": pid, "quantity": 3},
    )
    assert add2.status_code == 200
    assert add2.json()["total"] == "150.00"

    conf2 = client.post(f"/orders/{order2_id}/confirm", headers=alice_h)
    assert conf2.status_code == 200
    assert conf2.json()["status"] == "CONFIRMED"
    assert client.get(f"/products/{pid}/stock", headers=admin_h).json()["available_stock"] == 2

    # RN-05: re-confirm and add_item on confirmed order -> 409
    assert client.post(f"/orders/{order2_id}/confirm", headers=alice_h).status_code == 409
    assert (
        client.post(
            f"/orders/{order2_id}/items",
            headers=alice_h,
            json={"product_id": pid, "quantity": 1},
        ).status_code
        == 409
    )

    # RN-07: Bob cannot read or modify Alice's order (403)
    assert client.get(f"/orders/{order2_id}", headers=bob_h).status_code == 403
    assert (
        client.post(
            f"/orders/{order2_id}/items",
            headers=bob_h,
            json={"product_id": pid, "quantity": 1},
        ).status_code
        == 403
    )
    assert client.post(f"/orders/{order2_id}/confirm", headers=bob_h).status_code == 403
    assert client.get("/orders", headers=bob_h).json() == []

    # ADMIN sees all orders
    assert len(client.get("/orders", headers=admin_h).json()) == 2
    assert client.get(f"/orders/{order2_id}", headers=admin_h).status_code == 200
