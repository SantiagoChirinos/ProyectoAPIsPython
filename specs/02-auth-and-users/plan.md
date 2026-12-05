# Plan Técnico — Feature 2: `02-auth-and-users`

## 1. Diseño por Capas (Arquitectura Hexagonal)
- **Dominio (`app/domain/` — Python puro):**
  - `enums.py`: `UserRole(StrEnum)` (`ADMIN`, `CUSTOMER`).
  - `exceptions.py`: `DomainError`, `DuplicateEmailError`, `InvalidCredentialsError`, `InvalidTokenError`, `ForbiddenRoleError`, `InvalidUserDataError`.
  - `entities/user.py`: Dataclass `User(id: UUID, email: str, password_hash: str, role: UserRole, created_at: datetime)` con normalización de `email` (`strip().lower()`) y validación de formato básico y `password_hash` no vacío.
  - `ports/repositories.py`: `@runtime_checkable class UserRepositoryProtocol(Protocol)` (`get_by_id`, `get_by_email`, `save`).
  - `ports/security.py`: `TokenPayload`, `@runtime_checkable` `PasswordHasherProtocol`, `TokenServiceProtocol`, `ClockProtocol`.

- **Aplicación (`app/application/` — Python puro):**
  - `dtos/auth_dtos.py`: `RegisterCustomerInput`, `UserOutput`, `AuthenticateUserInput`, `TokenOutput`, `AuthenticatedUser`.
  - `use_cases/auth/register_customer.py`: `RegisterCustomerUseCase` (valida password `>= 8`, verifica email duplicado, hashea con `PasswordHasherProtocol`, fuerza `UserRole.CUSTOMER`, asigna `uuid4()`).
  - `use_cases/auth/authenticate_user.py`: `AuthenticateUserUseCase` (normaliza email, verifica hash, emite JWT con `TokenServiceProtocol`).
  - `use_cases/auth/ensure_initial_admin.py`: `EnsureInitialAdminUseCase` (verifica existencia por email; si no existe, crea `ADMIN` con contraseña hasheada).

- **Infraestructura (`app/infrastructure/`):**
  - `security/`: `Argon2PasswordHasher` (`argon2-cffi`), `JwtTokenService` (`PyJWT`), `SystemUtcClock`.
  - `persistence/`:
    - `models.py`: `UserModel(SQLModel, table=True)` (`__tablename__ = "users"`, `id: UUID` PK, `email` único indexado, `password_hash`, `role`, `created_at`).
    - `mappers.py`: `user_model_to_domain`, `user_domain_to_model`.
    - `repositories/user_repository.py`: `SqlModelUserRepository` capturando `IntegrityError` → `DuplicateEmailError`.
  - `alembic/`: `env.py` importa `app.infrastructure.persistence.models`; migración `0001_create_users_table.py`.
  - `http/`:
    - `schemas/auth.py`: `RegisterRequest` (`ConfigDict(extra="forbid")`), `UserResponse`, `TokenResponse`.
    - `auth_dependencies.py`: `get_current_user` (AuthN → `401`), `require_roles(*roles)` (AuthZ → `403`).
    - `exception_handlers.py`: Mapeo global de `DomainError` a códigos HTTP (`401`, `403`, `409`, `422`).
    - `routers/auth.py`: `POST /auth/register`, `POST /auth/token`, `GET /auth/me`.
  - `config/dependencies.py` y `app/main.py`: Wiring de dependencias y `lifespan` ejecutando `EnsureInitialAdminUseCase`.
  - `Dockerfile`: `CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"]`.

## 2. Estrategia TDD (`RED -> GREEN -> REFACTOR`)
1. **RED:** Crear fakes en memoria (`tests/fakes/in_memory_auth.py`) y pruebas unitarias/integración (`test_user_entity.py`, `test_register_customer.py`, `test_authenticate_user.py`, `test_ensure_initial_admin.py`, `test_security_adapters.py`, `test_auth_api.py`). Confirmar fallo.
2. **GREEN:** Implementar dominio, aplicación, adaptadores de seguridad, persistencia/Alembic y rutas HTTP hasta pasar todas las pruebas.
3. **REFACTOR + Verificación:** Añadir `test_user_repository_postgres.py`, ejecutar `pytest` local y dentro de Docker contra PostgreSQL real, verificar `alembic current` y flujos HTTP en vivo.
