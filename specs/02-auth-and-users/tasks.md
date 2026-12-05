# Tareas — Feature 2: `02-auth-and-users`

## Bloque 1: Especificación SDD
- [x] Crear `specs/02-auth-and-users/spec.md`.
- [x] Crear `specs/02-auth-and-users/plan.md`.
- [x] Crear `specs/02-auth-and-users/tasks.md`.

## Bloque 2: TDD RED — Fakes y Pruebas
- [x] Crear `tests/fakes/in_memory_auth.py` (`InMemoryUserRepository`, `FakePasswordHasher`, `FakeTokenService`, `FixedClock`).
- [x] **RED:** Crear `tests/unit/domain/test_user_entity.py`.
- [x] **RED:** Crear `tests/unit/application/test_register_customer.py`.
- [x] **RED:** Crear `tests/unit/application/test_authenticate_user.py`.
- [x] **RED:** Crear `tests/unit/application/test_ensure_initial_admin.py`.
- [x] **RED:** Crear `tests/unit/infrastructure/test_security_adapters.py`.
- [x] **RED:** Crear `tests/integration/api/test_auth_api.py`.
- [x] Ejecutar `pytest -v` y confirmar fase **RED**.

## Bloque 3: Dominio y Aplicación (Python Puro)
- [x] Implementar `app/domain/enums.py`, `app/domain/exceptions.py`, `app/domain/entities/user.py`.
- [x] Implementar `app/domain/ports/repositories.py` y `app/domain/ports/security.py`.
- [x] Implementar `app/application/dtos/auth_dtos.py` y casos de uso `register_customer.py`, `authenticate_user.py`, `ensure_initial_admin.py`.

## Bloque 4: Infraestructura — Seguridad, Persistencia y Alembic
- [x] Implementar `app/infrastructure/security/{clock.py, password_hasher.py, jwt_service.py}`.
- [x] Implementar `app/infrastructure/persistence/{models.py, mappers.py, repositories/user_repository.py}`.
- [x] Actualizar `alembic/env.py` y crear `alembic/versions/0001_create_users_table.py`.

## Bloque 5: Infraestructura — HTTP FastAPI, Lifespan y Wiring
- [x] Implementar `app/infrastructure/http/schemas/auth.py`.
- [x] Implementar `app/infrastructure/config/dependencies.py`, `app/infrastructure/http/auth_dependencies.py`, `app/infrastructure/http/exception_handlers.py`.
- [x] Implementar `app/infrastructure/http/routers/auth.py` y actualizar `app/main.py` y `Dockerfile`.
- [x] Ejecutar `pytest -v` local y confirmar fase **GREEN** (`25 passed`).

## Bloque 6: Persistencia PostgreSQL y Verificación Integral
- [x] Crear `tests/integration/persistence/test_user_repository_postgres.py`.
- [x] Ejecutar `docker compose up -d --build`.
- [x] Verificar `docker compose exec -T api alembic current` (`0001_create_users_table (head)`).
- [x] Verificar `docker compose exec -T api pytest -v` (`27 passed` contra PostgreSQL real).
- [x] Verificar flujos HTTP en vivo (`POST /auth/token` ADMIN inicial, idempotencia tras `docker compose restart api`, `POST /auth/register` bloqueando `ADMIN`, registro/login `CUSTOMER`, `GET /auth/me`).

## Bloque 7: Cierre del Hito
- [x] Actualizar `specs/02-auth-and-users/tasks.md`, `memory.md` y `docs/PROMPTS.md`.
- [x] Verificar `git status -s` sin secretos ni `.env` rastreados.
