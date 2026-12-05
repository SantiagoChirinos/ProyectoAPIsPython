import jwt
from fastapi import Depends
from fastapi.testclient import TestClient

from app.application.dtos.auth_dtos import AuthenticatedUser
from app.domain.enums import UserRole
from app.infrastructure.config.dependencies import get_user_repository
from app.infrastructure.config.settings import get_settings
from app.infrastructure.http.auth_dependencies import require_roles
from app.main import create_app
from tests.fakes.in_memory_auth import InMemoryUserRepository


def _build_test_client() -> tuple[TestClient, InMemoryUserRepository]:
    repo = InMemoryUserRepository()
    app = create_app(init_admin_on_startup=False)
    app.dependency_overrides[get_user_repository] = lambda: repo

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

    return TestClient(app), repo


def test_register_customer_success_and_blocks_admin_self_assignment() -> None:
    client, repo = _build_test_client()

    res = client.post(
        "/auth/register",
        json={"email": "client1@example.com", "password": "strongpassword"},
    )
    assert res.status_code == 201
    body = res.json()
    assert body["email"] == "client1@example.com"
    assert body["role"] == "CUSTOMER"
    assert "password_hash" not in body
    assert "password" not in body

    blocked = client.post(
        "/auth/register",
        json={"email": "hacker@example.com", "password": "strongpassword", "role": "ADMIN"},
    )
    assert blocked.status_code == 422
    assert repo.get_by_email("hacker@example.com") is None

    dup = client.post(
        "/auth/register",
        json={"email": "client1@example.com", "password": "strongpassword"},
    )
    assert dup.status_code == 409


def test_token_authentication_and_me_endpoint() -> None:
    client, _ = _build_test_client()
    client.post(
        "/auth/register",
        json={"email": "client2@example.com", "password": "strongpassword"},
    )

    token_res = client.post(
        "/auth/token",
        data={"username": "client2@example.com", "password": "strongpassword"},
    )
    assert token_res.status_code == 200
    token_data = token_res.json()
    assert token_data["token_type"] == "bearer"

    settings = get_settings()
    decoded = jwt.decode(
        token_data["access_token"],
        settings.jwt_secret_key,
        algorithms=[settings.jwt_algorithm],
    )
    assert decoded["role"] == "CUSTOMER"
    assert "sub" in decoded

    bad_res = client.post(
        "/auth/token",
        data={"username": "client2@example.com", "password": "wrongpassword"},
    )
    assert bad_res.status_code == 401

    me_res = client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {token_data['access_token']}"},
    )
    assert me_res.status_code == 200
    assert me_res.json()["email"] == "client2@example.com"
    assert me_res.json()["role"] == "CUSTOMER"

    assert client.get("/auth/me").status_code == 401
    assert (
        client.get("/auth/me", headers={"Authorization": "Bearer invalid.jwt.token"}).status_code
        == 401
    )


def test_role_based_authorization_separates_401_and_403() -> None:
    client, _ = _build_test_client()
    client.post(
        "/auth/register",
        json={"email": "client3@example.com", "password": "strongpassword"},
    )
    token = client.post(
        "/auth/token",
        data={"username": "client3@example.com", "password": "strongpassword"},
    ).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    assert client.get("/_test/admin-only").status_code == 401
    assert client.get("/_test/admin-only", headers=headers).status_code == 403
    assert client.get("/_test/customer-only", headers=headers).status_code == 200
