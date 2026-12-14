# Especificación — Feature 2: `02-auth-and-users`

## 1. Necesidad
Implementar la gestión de usuarios, perfiles (`ADMIN` y `CUSTOMER`), registro público exclusivo para clientes, autenticación mediante OAuth2 + JWT, separación estricta entre autenticación y autorización por rol, y creación idempotente del usuario `ADMIN` inicial al arrancar la aplicación.

## 2. Alcance
### Incluye
- Entidad pura `User` con identificador `UUID`, `email` único, `password_hash`, `role` (`ADMIN` | `CUSTOMER`) y `created_at`.
- Puertos `typing.Protocol`: `UserRepositoryProtocol`, `PasswordHasherProtocol`, `TokenServiceProtocol`, `ClockProtocol`.
- Casos de uso: `RegisterCustomerUseCase`, `AuthenticateUserUseCase`, `EnsureInitialAdminUseCase`.
- Adaptadores de seguridad: `Argon2PasswordHasher` (`argon2-cffi`) y `JwtTokenService` (`PyJWT`).
- Persistencia PostgreSQL con `UserModel` (`SQLModel`, `table=True`) aislado en infraestructura y migración Alembic `0001_create_users_table`.
- Endpoints FastAPI: `POST /auth/register`, `POST /auth/token`, `GET /auth/me`.
- Dependencias `get_current_user` (AuthN → `401`) y `require_roles` (AuthZ → `403`).
- Bootstrap idempotente del `ADMIN` inicial en `lifespan` usando variables de entorno.

### Fuera de alcance
- Recuperación de contraseñas, verificación de correo o administración completa de usuarios (Sección 5.2 y 27 de `proyecto_final.pdf`).
- Gestión de productos y pedidos (Features 3 y 4).

## 3. Requisitos Funcionales y No Funcionales
- **RF-01 (Registro de clientes):** `POST /auth/register` crea usuarios exclusivamente con perfil `CUSTOMER` y `UUID`. Rechaza con `422` cualquier intento de enviar `role` (incluyendo `ADMIN`) y con `409` correos duplicados.
- **RF-02 (Autenticación OAuth2 + JWT):** `POST /auth/token` recibe `OAuth2PasswordRequestForm` (`username` = `email`, `password`), verifica contraseña con Argon2id y emite un JWT con `sub` (UUID) y `role`. Credenciales inválidas retornan `401`.
- **RF-03 (Administrador inicial idempotente):** Al iniciar la aplicación, si no existe el usuario `INITIAL_ADMIN_EMAIL`, lo crea con perfil `ADMIN` y contraseña hasheada. Si ya existe, no lo duplica.
- **RF-04 (Separación Autenticación vs Autorización):**
  - Token faltante, malformado, expirado o de usuario inexistente → `401 Unauthorized`.
  - Usuario autenticado cuyo perfil no tiene permiso → `403 Forbidden`.
- **RF-05 (Identidad autenticada):** `GET /auth/me` retorna el perfil del usuario autenticado (`id`, `email`, `role`) sin exponer `password_hash`.
- **RF-06 (Persistencia UUID):** La tabla `users` en PostgreSQL usa `UUID` como clave primaria y almacena contraseñas hasheadas con Argon2id (nunca texto plano).

## 4. Criterios de Aceptación
- **CA-01:** `POST /auth/register` con email y password válidos retorna `201` con `role: "CUSTOMER"` y `id` UUID, sin `password_hash`.
- **CA-02:** `POST /auth/register` enviando `"role": "ADMIN"` retorna `422` y no crea el usuario.
- **CA-03:** `POST /auth/token` con credenciales válidas retorna `200` y `access_token` JWT decodificable con `sub` y `role`; con credenciales inválidas retorna `401`.
- **CA-04:** `GET /auth/me` sin token o con token inválido retorna `401`; con token válido retorna `200`.
- **CA-05:** Endpoints protegidos por `require_roles(UserRole.ADMIN)` retornan `403` para `CUSTOMER` y `200` para `ADMIN`.
- **CA-06:** Al iniciar o reiniciar la API, el `ADMIN` inicial existe una única vez en PostgreSQL.

## 5. Trazabilidad
| Requisito | Referencia en `proyecto_final.pdf` |
| :--- | :--- |
| RF-01, RF-06 | Secciones 5, 5.1, 7 (UUID) y 16 (TDD) |
| RF-02, RF-04, RF-05 | Secciones 6, 11 (OAuth2 + JWT, AuthN vs AuthZ) |
| RF-03 | Sección 5.2 (Administrador inicial) |
| RF-06 | Sección 12 (Persistencia PostgreSQL) |

## 6. Matriz de Trazabilidad (Criterio → Prueba)
| Criterio | Pruebas automatizadas |
| :--- | :--- |
| CA-01 | `tests/integration/api/test_auth_api.py::test_register_valid_customer_returns_201_with_customer_role`<br>`tests/integration/api/test_auth_api.py::test_register_response_does_not_expose_password`<br>`tests/integration/api/test_auth_api.py::test_register_rejects_duplicate_email`<br>`tests/unit/application/test_register_customer.py::test_register_customer_creates_customer_with_uuid_and_hashed_password` |
| CA-02 | `tests/integration/api/test_auth_api.py::test_register_rejects_admin_self_assignment` |
| CA-03 | `tests/integration/api/test_auth_api.py::test_token_with_valid_credentials_returns_jwt_with_sub_and_role`<br>`tests/integration/api/test_auth_api.py::test_token_with_wrong_password_returns_401`<br>`tests/integration/api/test_auth_api.py::test_token_with_unknown_email_returns_401`<br>`tests/unit/application/test_authenticate_user.py::test_authenticate_user_rejects_wrong_password` |
| CA-04 | `tests/integration/api/test_auth_api.py::test_me_with_valid_token_returns_current_user`<br>`tests/integration/api/test_auth_api.py::test_me_without_token_returns_401`<br>`tests/integration/api/test_auth_api.py::test_me_with_invalid_token_returns_401` |
| CA-05 | `tests/integration/api/test_auth_api.py::test_admin_only_route_allows_admin`<br>`tests/integration/api/test_auth_api.py::test_admin_only_route_rejects_customer_with_403`<br>`tests/integration/api/test_auth_api.py::test_admin_only_route_rejects_unauthenticated_with_401`<br>`tests/integration/api/test_auth_api.py::test_customer_only_route_allows_customer`<br>`tests/integration/api/test_auth_api.py::test_customer_only_route_rejects_admin_with_403` |
| CA-06 | `tests/integration/persistence/test_user_repository_postgres.py::test_ensure_initial_admin_is_idempotent_on_postgres`<br>`tests/unit/application/test_ensure_initial_admin.py::test_ensure_initial_admin_creates_admin_when_missing_and_is_idempotent` |
