from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import OperationalError
from sqlmodel import Session, select

from app.infrastructure.config.database import get_engine
from app.infrastructure.config.settings import get_settings
from app.infrastructure.persistence.models import OrderModel, ProductModel, UserModel
from app.main import create_app


def _postgres_is_reachable() -> bool:
    try:
        with Session(get_engine()) as session:
            session.exec(text("SELECT 1"))
        return True
    except OperationalError:
        return False


@pytest.mark.skipif(not _postgres_is_reachable(), reason="PostgreSQL not reachable in this env")
def test_full_e2e_flow_against_real_postgresql() -> None:
    """Exercise the complete REST API against real PostgreSQL with zero fakes."""
    settings = get_settings()
    suffix = uuid4().hex[:8]
    cust_a_email = f"e2e_a_{suffix}@example.com"
    cust_b_email = f"e2e_b_{suffix}@example.com"
    created_product_ids: list[UUID] = []
    created_order_ids: list[UUID] = []

    try:
        with TestClient(create_app(init_admin_on_startup=True)) as client:
            # 1. Initial ADMIN logs in
            admin_tok = client.post(
                "/auth/token",
                data={
                    "username": settings.initial_admin_email,
                    "password": settings.initial_admin_password,
                },
            )
            assert admin_tok.status_code == 200
            admin_h = {"Authorization": f"Bearer {admin_tok.json()['access_token']}"}
            assert client.get("/auth/me", headers=admin_h).json()["role"] == "ADMIN"

            # 2. ADMIN creates 2 products
            p1_res = client.post(
                "/products",
                headers=admin_h,
                json={"name": f"E2E P1 {suffix}", "price": "30.00", "available_stock": 10},
            )
            assert p1_res.status_code == 201
            p1_id = p1_res.json()["id"]
            created_product_ids.append(UUID(p1_id))

            p2_res = client.post(
                "/products",
                headers=admin_h,
                json={"name": f"E2E P2 {suffix}", "price": "15.50", "available_stock": 2},
            )
            assert p2_res.status_code == 201
            p2_id = p2_res.json()["id"]
            created_product_ids.append(UUID(p2_id))

            # 3. Public registration blocks ADMIN self-assignment
            assert (
                client.post(
                    "/auth/register",
                    json={
                        "email": f"evil_{suffix}@example.com",
                        "password": "strongpassword",
                        "role": "ADMIN",
                    },
                ).status_code
                == 422
            )

            # 4. Register & login Customer A and Customer B
            assert (
                client.post(
                    "/auth/register",
                    json={"email": cust_a_email, "password": "strongpassword"},
                ).status_code
                == 201
            )
            assert (
                client.post(
                    "/auth/register",
                    json={"email": cust_b_email, "password": "strongpassword"},
                ).status_code
                == 201
            )

            a_tok = client.post(
                "/auth/token", data={"username": cust_a_email, "password": "strongpassword"}
            ).json()["access_token"]
            a_h = {"Authorization": f"Bearer {a_tok}"}

            b_tok = client.post(
                "/auth/token", data={"username": cust_b_email, "password": "strongpassword"}
            ).json()["access_token"]
            b_h = {"Authorization": f"Bearer {b_tok}"}

            # 5. Customer A cannot create products or inspect/modify stock (RN-08)
            assert (
                client.post(
                    "/products",
                    headers=a_h,
                    json={"name": "Forbidden", "price": "1.00", "available_stock": 1},
                ).status_code
                == 403
            )
            assert client.get(f"/products/{p1_id}/stock", headers=a_h).status_code == 403
            assert (
                client.patch(
                    f"/products/{p1_id}/stock", headers=a_h, json={"available_stock": 99}
                ).status_code
                == 403
            )

            # 6. Customer A creates order, tests RN-02, RN-01, RN-06, RN-03 atomic rollback
            order_res = client.post("/orders", headers=a_h)
            assert order_res.status_code == 201
            order_id = order_res.json()["id"]
            created_order_ids.append(UUID(order_id))

            assert client.post(f"/orders/{order_id}/confirm", headers=a_h).status_code == 400
            assert (
                client.post(
                    f"/orders/{order_id}/items",
                    headers=a_h,
                    json={"product_id": p1_id, "quantity": 0},
                ).status_code
                == 400
            )

            assert (
                client.post(
                    f"/orders/{order_id}/items",
                    headers=a_h,
                    json={"product_id": p1_id, "quantity": 4},
                ).status_code
                == 200
            )
            add_p2 = client.post(
                f"/orders/{order_id}/items",
                headers=a_h,
                json={"product_id": p2_id, "quantity": 3},
            )
            assert add_p2.status_code == 200
            assert add_p2.json()["total"] == "166.50"

            assert client.post(f"/orders/{order_id}/confirm", headers=a_h).status_code == 409
            assert client.get(f"/products/{p1_id}/stock", headers=admin_h).json()["available_stock"] == 10

            # 7. ADMIN restocks P2 to 5, Customer A confirms (RN-04)
            assert (
                client.patch(
                    f"/products/{p2_id}/stock", headers=admin_h, json={"available_stock": 5}
                ).status_code
                == 200
            )
            conf_res = client.post(f"/orders/{order_id}/confirm", headers=a_h)
            assert conf_res.status_code == 200
            assert conf_res.json()["status"] == "CONFIRMED"
            assert client.get(f"/products/{p1_id}/stock", headers=admin_h).json()["available_stock"] == 6
            assert client.get(f"/products/{p2_id}/stock", headers=admin_h).json()["available_stock"] == 2

            # 8. RN-05: re-confirm and add_item on confirmed order -> 409
            assert client.post(f"/orders/{order_id}/confirm", headers=a_h).status_code == 409
            assert (
                client.post(
                    f"/orders/{order_id}/items",
                    headers=a_h,
                    json={"product_id": p1_id, "quantity": 1},
                ).status_code
                == 409
            )

            # 9. RN-07: Customer B cannot access Customer A's order; ADMIN can
            assert client.get(f"/orders/{order_id}", headers=b_h).status_code == 403
            assert client.get("/orders", headers=b_h).json() == []
            assert client.get(f"/orders/{order_id}", headers=admin_h).status_code == 200
            assert any(o["id"] == order_id for o in client.get("/orders", headers=admin_h).json())
    finally:
        with Session(get_engine()) as session:
            for oid in created_order_ids:
                order = session.get(OrderModel, oid)
                if order:
                    session.delete(order)
            session.commit()
            for pid in created_product_ids:
                product = session.get(ProductModel, pid)
                if product:
                    session.delete(product)
            for email in (cust_a_email, cust_b_email):
                user = session.exec(select(UserModel).where(UserModel.email == email)).first()
                if user:
                    session.delete(user)
            session.commit()
