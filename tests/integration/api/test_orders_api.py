"""Pruebas de API de pedidos y confirmación (spec 04-orders-and-confirmation)."""
from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient

from app.domain.exceptions import ConcurrentModificationError
from tests.integration.api.conftest import ApiContext, Headers

CreateProduct = Callable[..., dict]
CreateOrder = Callable[[Headers], str]


def _add_item(client: TestClient, headers: Headers, order_id: str, product_id: str, quantity: int):
    return client.post(
        f"/orders/{order_id}/items",
        headers=headers,
        json={"product_id": product_id, "quantity": quantity},
    )


def _stock(client: TestClient, admin_headers: Headers, product_id: str) -> int:
    return client.get(f"/products/{product_id}/stock", headers=admin_headers).json()[
        "available_stock"
    ]


# --- Creación de pedidos (CA-01) -------------------------------------------------


def test_customer_creates_pending_order_with_zero_total(
    client: TestClient, alice_headers: Headers
) -> None:
    res = client.post("/orders", headers=alice_headers)

    assert res.status_code == 201
    assert res.json()["status"] == "PENDING"
    assert res.json()["total"] == "0.00"
    assert res.json()["items"] == []


def test_admin_cannot_create_order(client: TestClient, admin_headers: Headers) -> None:
    assert client.post("/orders", headers=admin_headers).status_code == 403


def test_unauthenticated_cannot_create_order(client: TestClient) -> None:
    assert client.post("/orders").status_code == 401


# --- Ítems y total (CA-02) --------------------------------------------------------


@pytest.mark.parametrize("quantity", [0, -1], ids=["zero", "negative"])
def test_add_item_with_invalid_quantity_returns_400(
    client: TestClient,
    alice_headers: Headers,
    create_product: CreateProduct,
    create_order: CreateOrder,
    quantity: int,
) -> None:
    product_id = create_product()["id"]
    order_id = create_order(alice_headers)

    res = _add_item(client, alice_headers, order_id, product_id, quantity)

    assert res.status_code == 400
    assert client.get(f"/orders/{order_id}", headers=alice_headers).json()["items"] == []


def test_add_item_calculates_total_from_price_and_quantity(
    client: TestClient,
    alice_headers: Headers,
    create_product: CreateProduct,
    create_order: CreateOrder,
) -> None:
    headphones = create_product(name="Headphones", price="50.00", available_stock=5)["id"]
    cable = create_product(name="Cable", price="2.50", available_stock=10)["id"]
    order_id = create_order(alice_headers)

    first = _add_item(client, alice_headers, order_id, headphones, 3)
    second = _add_item(client, alice_headers, order_id, cable, 4)

    assert first.status_code == 200
    assert first.json()["total"] == "150.00"
    assert second.status_code == 200
    assert second.json()["total"] == "160.00"


# --- Confirmación (CA-03, CA-04, CA-05) ------------------------------------------


def test_confirm_empty_order_returns_400(
    client: TestClient, alice_headers: Headers, create_order: CreateOrder
) -> None:
    order_id = create_order(alice_headers)

    res = client.post(f"/orders/{order_id}/confirm", headers=alice_headers)

    assert res.status_code == 400
    assert client.get(f"/orders/{order_id}", headers=alice_headers).json()["status"] == "PENDING"


def test_confirm_with_insufficient_stock_returns_409_and_keeps_all_stock(
    client: TestClient,
    admin_headers: Headers,
    alice_headers: Headers,
    create_product: CreateProduct,
    create_order: CreateOrder,
) -> None:
    keyboard = create_product(name="Keyboard", price="50.00", available_stock=10)["id"]
    mouse = create_product(name="Mouse", price="25.00", available_stock=2)["id"]
    order_id = create_order(alice_headers)
    _add_item(client, alice_headers, order_id, keyboard, 3)
    _add_item(client, alice_headers, order_id, mouse, 5)

    res = client.post(f"/orders/{order_id}/confirm", headers=alice_headers)

    assert res.status_code == 409
    assert _stock(client, admin_headers, keyboard) == 10
    assert _stock(client, admin_headers, mouse) == 2
    assert client.get(f"/orders/{order_id}", headers=alice_headers).json()["status"] == "PENDING"


def test_confirm_valid_order_returns_confirmed_and_reduces_stock(
    client: TestClient,
    admin_headers: Headers,
    alice_headers: Headers,
    create_product: CreateProduct,
    create_order: CreateOrder,
) -> None:
    product_id = create_product(price="50.00", available_stock=5)["id"]
    order_id = create_order(alice_headers)
    _add_item(client, alice_headers, order_id, product_id, 3)

    res = client.post(f"/orders/{order_id}/confirm", headers=alice_headers)

    assert res.status_code == 200
    assert res.json()["status"] == "CONFIRMED"
    assert res.json()["total"] == "150.00"
    assert _stock(client, admin_headers, product_id) == 2


@pytest.fixture
def confirmed_order(
    client: TestClient,
    alice_headers: Headers,
    create_product: CreateProduct,
    create_order: CreateOrder,
) -> tuple[str, str]:
    """Pedido de Alice ya confirmado: devuelve (order_id, product_id)."""
    product_id = create_product(price="50.00", available_stock=5)["id"]
    order_id = create_order(alice_headers)
    _add_item(client, alice_headers, order_id, product_id, 3)
    assert client.post(f"/orders/{order_id}/confirm", headers=alice_headers).status_code == 200
    return order_id, product_id


def test_reconfirm_confirmed_order_returns_409_without_reducing_stock(
    client: TestClient,
    admin_headers: Headers,
    alice_headers: Headers,
    confirmed_order: tuple[str, str],
) -> None:
    order_id, product_id = confirmed_order

    res = client.post(f"/orders/{order_id}/confirm", headers=alice_headers)

    assert res.status_code == 409
    assert _stock(client, admin_headers, product_id) == 2


def test_add_item_to_confirmed_order_returns_409(
    client: TestClient, alice_headers: Headers, confirmed_order: tuple[str, str]
) -> None:
    order_id, product_id = confirmed_order

    assert _add_item(client, alice_headers, order_id, product_id, 1).status_code == 409


def test_add_item_concurrent_conflict_returns_409(
    api: ApiContext,
    alice_headers: Headers,
    create_product: CreateProduct,
    create_order: CreateOrder,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """H-09: un conflicto de inserción duplicada (red de seguridad) responde 409, no 500."""
    product_id = create_product()["id"]
    order_id = create_order(alice_headers)

    def _conflict(_order):
        raise ConcurrentModificationError("The order was modified concurrently. Retry.")

    monkeypatch.setattr(api.orders, "update", _conflict)

    res = _add_item(api.client, alice_headers, order_id, product_id, 1)

    assert res.status_code == 409
    assert "concurrently" in res.json()["detail"]


# --- Propiedad del pedido (CA-06) -------------------------------------------------


def test_customer_cannot_read_another_customers_order(
    client: TestClient, alice_headers: Headers, bob_headers: Headers, create_order: CreateOrder
) -> None:
    order_id = create_order(alice_headers)

    assert client.get(f"/orders/{order_id}", headers=bob_headers).status_code == 403


def test_customer_cannot_add_items_to_another_customers_order(
    client: TestClient,
    alice_headers: Headers,
    bob_headers: Headers,
    create_product: CreateProduct,
    create_order: CreateOrder,
) -> None:
    product_id = create_product()["id"]
    order_id = create_order(alice_headers)

    res = _add_item(client, bob_headers, order_id, product_id, 1)

    assert res.status_code == 403
    assert client.get(f"/orders/{order_id}", headers=alice_headers).json()["items"] == []


def test_customer_cannot_confirm_another_customers_order(
    client: TestClient,
    admin_headers: Headers,
    alice_headers: Headers,
    bob_headers: Headers,
    create_product: CreateProduct,
    create_order: CreateOrder,
) -> None:
    product_id = create_product(available_stock=5)["id"]
    order_id = create_order(alice_headers)
    _add_item(client, alice_headers, order_id, product_id, 1)

    res = client.post(f"/orders/{order_id}/confirm", headers=bob_headers)

    assert res.status_code == 403
    assert _stock(client, admin_headers, product_id) == 5


def test_customer_lists_only_own_orders(
    client: TestClient, alice_headers: Headers, bob_headers: Headers, create_order: CreateOrder
) -> None:
    alice_order = create_order(alice_headers)

    assert client.get("/orders", headers=bob_headers).json() == []
    alice_orders = client.get("/orders", headers=alice_headers).json()
    assert [order["id"] for order in alice_orders] == [alice_order]


# --- Acceso administrativo (CA-07) ------------------------------------------------


def test_admin_lists_all_orders(
    client: TestClient,
    admin_headers: Headers,
    alice_headers: Headers,
    bob_headers: Headers,
    create_order: CreateOrder,
) -> None:
    create_order(alice_headers)
    create_order(bob_headers)

    assert len(client.get("/orders", headers=admin_headers).json()) == 2


def test_admin_can_read_any_order(
    client: TestClient, admin_headers: Headers, alice_headers: Headers, create_order: CreateOrder
) -> None:
    order_id = create_order(alice_headers)

    res = client.get(f"/orders/{order_id}", headers=admin_headers)

    assert res.status_code == 200
    assert res.json()["id"] == order_id
