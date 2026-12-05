# Memoria del Proyecto — API de Gestión de Pedidos y Stock

## 1. Proyecto e Integrantes
- **Proyecto:** API de Gestión de Pedidos y Stock (UCAB — Desarrollo de APIs con Python).
- **Integrantes:** Alejandra Teixeira, Santiago Chirinos.
- **Repositorio:** Rama `master` (pendiente primer commit).

## 2. Estado Actual
- **Feature 1 (`01-project-setup`):** **Completada y verificada**.
- **Feature 2 (`02-auth-and-users`):** **Completada y verificada**.
- **Feature 3 (`03-products-and-stock`):** **Completada y verificada**.
- **Feature 4 (`04-orders-and-confirmation`):** **Completada y verificada**.
- **Feature 5 (`05-integration-and-delivery`):** **Completada y verificada** (prueba E2E HTTP sobre PostgreSQL real, persistencia verificada tras `docker compose down` → `docker compose up -d`, `README.md` completo con los 11 apartados obligatorios y auditoría de seguridad).

## 3. Decisiones Arquitectónicas y Técnicas Tomadas
- **Arquitectura Hexagonal estricta:** `app/domain/` y `app/application/` son Python puro (cero dependencias de FastAPI, SQLModel, SQLAlchemy, PyJWT o argon2-cffi).
- **Inversión de dependencias:** Todo acceso a infraestructura pasa por puertos definidos con `typing.Protocol`.
- **Aislamiento de SQLModel:** Las clases con `table=True` residen exclusivamente en `app/infrastructure/persistence/models.py`; el dominio usa `dataclasses` puras.
- **Identificadores:** 100 % UUID como clave primaria y foránea en `Usuario`, `Producto`, `Pedido` y `Elemento de Pedido`.
- **Seguridad (bajo `Protocol`):** `PyJWT` para tokens de acceso JWT y `argon2-cffi` (Argon2id) para hashing de contraseñas.
- **Autenticación y registro:** `email` único por usuario; `POST /auth/token` usa `OAuth2PasswordRequestForm` (`username` = email); `POST /auth/register` usa `ConfigDict(extra="forbid")` con solo `email` y `password`, asignando de forma inmutable `UserRole.CUSTOMER`.
- **Control de stock:** Endpoints `GET /products/{id}/stock` y `PATCH /products/{id}/stock` restringidos exclusivamente al perfil `ADMIN`.
- **Pedidos y consistencia:** Precios y totales con `Decimal`; confirmación atómica mediante `UnitOfWorkProtocol` y `SELECT ... FOR UPDATE` en PostgreSQL.
- **Persistencia y contenedores:** PostgreSQL 16 en Docker Compose con volumen persistente `postgres_data` y migraciones gestionadas con Alembic.

## 4. Roadmap de Features y Progreso
| Feature | Estado | Artefactos SDD |
| :--- | :--- | :--- |
| `01-project-setup` | Completada | `specs/01-project-setup/{spec.md, plan.md, tasks.md}` |
| `02-auth-and-users` | Completada | `specs/02-auth-and-users/{spec.md, plan.md, tasks.md}` |
| `03-products-and-stock` | Completada | `specs/03-products-and-stock/{spec.md, plan.md, tasks.md}` |
| `04-orders-and-confirmation` | Completada | `specs/04-orders-and-confirmation/{spec.md, plan.md, tasks.md}` |
| `05-integration-and-delivery` | Completada | `specs/05-integration-and-delivery/{spec.md, plan.md, tasks.md}` |

## 5. Restricciones Vigentes
- Prohibido versionar archivos `.env`, secretos, tokens o contraseñas reales.
- Prohibido importar frameworks u ORMs dentro de `app/domain/` o `app/application/`.
- Flujo obligatorio por feature: `spec.md` → `plan.md` → `tasks.md` → `Tests (RED)` → `Implementación (GREEN)` → `Refactor` → `Verificación`.
- Commits semánticos (Conventional Commits) y atómicos.

## 6. Última Verificación Realizada
- `.venv\Scripts\python.exe -m pytest -q`: **44 passed, 5 skipped** (local; pruebas de Postgres se ejecutan en Docker).
- `docker compose exec -T api alembic current`: `0003_create_orders_tables (head)`.
- `docker compose exec -T api pytest -v`: **49 passed** en contenedor contra PostgreSQL real (0 skipped, 0 failed), incluyendo `test_e2e_postgres.py`.
- Persistencia real tras `docker compose down` → `docker compose up -d`: `PERSISTENCE_AFTER_DOWN_UP_OK` (stock, pedido confirmado y `ADMIN` único preservados).
- `git status -s`: sin `.env`, `.venv` ni secretos rastreados.

## 7. Próximo Paso
- Realizar commits semánticos en Git, subir al repositorio de GitHub del equipo y preparar la defensa oral.
