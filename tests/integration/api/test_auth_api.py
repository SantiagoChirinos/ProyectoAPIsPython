"""Pruebas de API de autenticación y autorización (spec 02-auth-and-users)."""
import jwt
from fastapi.testclient import TestClient

from app.infrastructure.config.settings import get_settings
from tests.integration.api.conftest import ALICE_EMAIL, ALICE_PASSWORD, ApiContext, Headers

NEW_CUSTOMER = {"email": "client1@example.com", "password": "strongpassword"}


# --- Registro (CA-01, CA-02) ---------------------------------------------------


def test_register_valid_customer_returns_201_with_customer_role(client: TestClient) -> None:
    res = client.post("/auth/register", json=NEW_CUSTOMER)

    assert res.status_code == 201
    body = res.json()
    assert body["email"] == NEW_CUSTOMER["email"]
    assert body["role"] == "CUSTOMER"
    assert "id" in body


def test_register_response_does_not_expose_password(client: TestClient) -> None:
    body = client.post("/auth/register", json=NEW_CUSTOMER).json()

    assert "password" not in body
    assert "password_hash" not in body


def test_register_rejects_admin_self_assignment(api: ApiContext) -> None:
    res = api.client.post(
        "/auth/register",
        json={"email": "hacker@example.com", "password": "strongpassword", "role": "ADMIN"},
    )

    assert res.status_code == 422
    assert api.users.get_by_email("hacker@example.com") is None


def test_register_rejects_duplicate_email(client: TestClient) -> None:
    client.post("/auth/register", json=NEW_CUSTOMER)

    assert client.post("/auth/register", json=NEW_CUSTOMER).status_code == 409


# --- Autenticación (CA-03) -----------------------------------------------------


def test_token_with_valid_credentials_returns_jwt_with_sub_and_role(client: TestClient) -> None:
    res = client.post("/auth/token", data={"username": ALICE_EMAIL, "password": ALICE_PASSWORD})

    assert res.status_code == 200
    token_data = res.json()
    assert token_data["token_type"] == "bearer"
    settings = get_settings()
    decoded = jwt.decode(
        token_data["access_token"],
        settings.jwt_secret_key,
        algorithms=[settings.jwt_algorithm],
    )
    assert decoded["role"] == "CUSTOMER"
    assert "sub" in decoded


def test_token_with_wrong_password_returns_401(client: TestClient) -> None:
    res = client.post("/auth/token", data={"username": ALICE_EMAIL, "password": "wrongpassword"})

    assert res.status_code == 401


def test_token_with_unknown_email_returns_401(client: TestClient) -> None:
    res = client.post(
        "/auth/token", data={"username": "nobody@example.com", "password": "strongpassword"}
    )

    assert res.status_code == 401


# --- Usuario autenticado (CA-04) -------------------------------------------------


def test_me_with_valid_token_returns_current_user(
    client: TestClient, alice_headers: Headers
) -> None:
    res = client.get("/auth/me", headers=alice_headers)

    assert res.status_code == 200
    assert res.json()["email"] == ALICE_EMAIL
    assert res.json()["role"] == "CUSTOMER"


def test_me_without_token_returns_401(client: TestClient) -> None:
    assert client.get("/auth/me").status_code == 401


def test_me_with_invalid_token_returns_401(client: TestClient) -> None:
    res = client.get("/auth/me", headers={"Authorization": "Bearer invalid.jwt.token"})

    assert res.status_code == 401


# --- Autorización por perfil (CA-05) --------------------------------------------


def test_admin_only_route_allows_admin(client: TestClient, admin_headers: Headers) -> None:
    res = client.get("/_test/admin-only", headers=admin_headers)

    assert res.status_code == 200
    assert res.json()["role"] == "ADMIN"


def test_admin_only_route_rejects_customer_with_403(
    client: TestClient, alice_headers: Headers
) -> None:
    assert client.get("/_test/admin-only", headers=alice_headers).status_code == 403


def test_admin_only_route_rejects_unauthenticated_with_401(client: TestClient) -> None:
    assert client.get("/_test/admin-only").status_code == 401


def test_customer_only_route_allows_customer(client: TestClient, alice_headers: Headers) -> None:
    assert client.get("/_test/customer-only", headers=alice_headers).status_code == 200


def test_customer_only_route_rejects_admin_with_403(
    client: TestClient, admin_headers: Headers
) -> None:
    assert client.get("/_test/customer-only", headers=admin_headers).status_code == 403
