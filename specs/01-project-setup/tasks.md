# Tareas — Feature 1: `01-project-setup`

## Bloque 1: Archivos Base del Repositorio
- [x] Crear `.gitignore` excluyendo `.env`, `.venv/`, `__pycache__/`, `.pytest_cache/`, `*.pyc`.
- [x] Crear `.env.example` con todas las variables requeridas y valores placeholder seguros.
- [x] Crear `requirements.txt` con FastAPI, SQLModel, Psycopg, Alembic, Pydantic Settings, PyJWT, argon2-cffi, Pytest y HTTPX.
- [x] Crear `pytest.ini` configurando `testpaths = tests` y `pythonpath = .`.

## Bloque 2: Esqueleto de Arquitectura Hexagonal
- [x] Crear paquetes vacíos (`__init__.py`) para `app/domain/{entities,ports}`, `app/application/{dtos,use_cases}` y `app/infrastructure/{config,security,persistence,http/routers}`.
- [x] Crear paquetes de pruebas (`tests/{unit,integration,fakes}`) y `tests/conftest.py`.

## Bloque 3: Ciclo TDD — Configuración, Aislamiento y `/health`
- [x] **RED:** Escribir `tests/unit/test_settings.py` validando carga de configuración.
- [x] **RED:** Escribir `tests/unit/test_hexagonal_boundaries.py` validando que `app/domain` y `app/application` no importan librerías de infraestructura.
- [x] **RED:** Escribir `tests/integration/test_health.py` esperando `200 OK` y `{"status": "ok"}` en `GET /health`.
- [x] **GREEN:** Implementar `app/infrastructure/config/settings.py` y `app/infrastructure/config/database.py`.
- [x] **GREEN:** Implementar `app/infrastructure/http/routers/health.py` y `app/main.py` (`create_app()`).
- [x] **REFACTOR:** Verificar estilo, tipado y ejecutar `pytest -v`.

## Bloque 4: Configuración de Alembic
- [x] Crear `alembic.ini`, `alembic/env.py` (conectado a `Settings.database_url` y `SQLModel.metadata`), `alembic/script.py.mako` y `alembic/versions/.gitkeep`.

## Bloque 5: Contenerización
- [x] Crear `Dockerfile` basado en `python:3.12-slim`.
- [x] Crear `docker-compose.yml` con servicios `api` y `db` (PostgreSQL 16 + volumen `postgres_data` + `healthcheck`).

## Bloque 6: Verificación Integral de Feature 1
- [x] Ejecutar `pytest -v` localmente y confirmar todos los tests en verde (`6 passed`).
- [x] Levantar servicios con `docker compose up -d --build` (usando `.env` local no versionado) y verificar `GET http://localhost:8000/health` (`{"status":"ok"}`).
- [x] Ejecutar `docker compose exec api alembic current` y `docker compose exec api pytest -v` (`6 passed`).
- [x] Verificar con `git status` que no existen secretos ni archivos `.env` rastreados.

## Bloque 7: Cierre del Hito
- [x] Actualizar `memory.md` con el estado completado de `01-project-setup` y próxima feature (`02-auth-and-users`).
- [x] Registrar el hito en `docs/PROMPTS.md`.
- [ ] Realizar commits semánticos sugeridos (pendiente ejecución por el equipo):
  - `docs: add project-setup SDD specs and initialize memory`
  - `chore: initialize hexagonal skeleton, docker compose and alembic`
  - `test: add settings, hexagonal boundary and healthcheck tests`
  - `feat: implement base settings and health endpoint`
