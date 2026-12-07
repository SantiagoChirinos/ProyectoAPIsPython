"""Pruebas de API de productos y stock (spec 03-products-and-stock)."""
from collections.abc import Callable
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from tests.integration.api.conftest import Headers

VALID_PRODUCT = {"name": "Desk Lamp", "description": "LED", "price": "39.99", "available_stock": 15}


# --- Creación (CA-01, CA-02) ----------------------------------------------------


def test_admin_creates_product_returns_201(client: TestClient, admin_headers: Headers) -> None:
    res = client.post("/products", headers=admin_headers, json=VALID_PRODUCT)

    assert res.status_code == 201
    created = res.json()
    assert "id" in created
    assert created["name"] == "Desk Lamp"
    assert created["description"] == "LED"
    assert created["price"] == "39.99"
    assert created["available_stock"] == 15


def test_customer_cannot_create_product(client: TestClient, alice_headers: Headers) -> None:
    res = client.post("/products", headers=alice_headers, json=VALID_PRODUCT)

    assert res.status_code == 403
    assert client.get("/products", headers=alice_headers).json() == []


def test_unauthenticated_cannot_create_product(client: TestClient) -> None:
    assert client.post("/products", json=VALID_PRODUCT).status_code == 401


@pytest.mark.parametrize(
    "invalid_field",
    [
        {"price": "0"},
        {"price": "-1.00"},
        {"available_stock": -1},
    ],
    ids=["price_zero", "price_negative", "stock_negative"],
)
def test_create_product_with_invalid_data_returns_422(
    client: TestClient, admin_headers: Headers, invalid_field: dict
) -> None:
    res = client.post("/products", headers=admin_headers, json={**VALID_PRODUCT, **invalid_field})

    assert res.status_code == 422


# --- Consulta (CA-03) ------------------------------------------------------------


def test_customer_can_list_products(
    client: TestClient, alice_headers: Headers, create_product: Callable[..., dict]
) -> None:
    create_product()

    res = client.get("/products", headers=alice_headers)

    assert res.status_code == 200
    assert len(res.json()) == 1


def test_customer_can_get_product_by_id(
    client: TestClient, alice_headers: Headers, create_product: Callable[..., dict]
) -> None:
    product_id = create_product()["id"]

    res = client.get(f"/products/{product_id}", headers=alice_headers)

    assert res.status_code == 200
    assert res.json()["id"] == product_id


def test_get_unknown_product_returns_404(client: TestClient, admin_headers: Headers) -> None:
    assert client.get(f"/products/{uuid4()}", headers=admin_headers).status_code == 404


def test_unauthenticated_cannot_list_products(client: TestClient) -> None:
    assert client.get("/products").status_code == 401


# --- Stock (CA-04) ---------------------------------------------------------------


def test_admin_can_query_stock(
    client: TestClient, admin_headers: Headers, create_product: Callable[..., dict]
) -> None:
    product_id = create_product(available_stock=15)["id"]

    res = client.get(f"/products/{product_id}/stock", headers=admin_headers)

    assert res.status_code == 200
    assert res.json()["available_stock"] == 15
    assert res.json()["in_stock"] is True


def test_customer_cannot_query_stock(
    client: TestClient, alice_headers: Headers, create_product: Callable[..., dict]
) -> None:
    product_id = create_product()["id"]

    assert client.get(f"/products/{product_id}/stock", headers=alice_headers).status_code == 403


def test_admin_can_update_stock(
    client: TestClient, admin_headers: Headers, create_product: Callable[..., dict]
) -> None:
    product_id = create_product(available_stock=15)["id"]

    res = client.patch(
        f"/products/{product_id}/stock", headers=admin_headers, json={"available_stock": 30}
    )

    assert res.status_code == 200
    assert res.json()["available_stock"] == 30


def test_customer_cannot_update_stock(
    client: TestClient,
    admin_headers: Headers,
    alice_headers: Headers,
    create_product: Callable[..., dict],
) -> None:
    product_id = create_product(available_stock=15)["id"]

    res = client.patch(
        f"/products/{product_id}/stock", headers=alice_headers, json={"available_stock": 99}
    )

    assert res.status_code == 403
    stock = client.get(f"/products/{product_id}/stock", headers=admin_headers).json()
    assert stock["available_stock"] == 15
