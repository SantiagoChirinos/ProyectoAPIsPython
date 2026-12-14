# Memoria del Proyecto — API de Gestión de Pedidos y Stock

## 1. Proyecto e Integrantes
- **Proyecto:** API de Gestión de Pedidos y Stock (UCAB — Desarrollo de APIs con Python).
- **Integrantes:** Alejandra Teixeira, Santiago Chirinos.
- **Repositorio:** `https://github.com/SantiagoChirinos/ProyectoAPIsPython` (público). Rama principal `main`; los cambios se hacen en ramas de trabajo y se fusionan en `main` con merge commit (`--no-ff`). Las fases 0 a 6 de la feature 6 se fusionaron el 14/12/2026 sin revisión en GitHub por el plazo de entrega.
- **Entrega:** 16/12/2026 23:59.

## 2. Estado Actual
- **Feature 1 (`01-project-setup`):** **Completada y verificada**.
- **Feature 2 (`02-auth-and-users`):** **Completada y verificada**.
- **Feature 3 (`03-products-and-stock`):** **Completada y verificada**.
- **Feature 4 (`04-orders-and-confirmation`):** **Completada y verificada**.
- **Feature 5 (`05-integration-and-delivery`):** **Completada y verificada** (prueba E2E HTTP sobre PostgreSQL real, persistencia verificada tras `docker compose down` → `docker compose up -d`, `README.md` completo con los 11 apartados obligatorios y auditoría de seguridad).
- **Feature 6 (`06-review-hardening`):** **Completada y verificada** (14/12/2026). Correcciones derivadas de la revisión del 06/12/2026 (hallazgos H-01 a H-14). Quedan a cargo del equipo el ensayo de la demo y la defensa, y la entrega de la URL.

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
- **Puertos del host configurables:** PostgreSQL se publica en `5433` por defecto (`POSTGRES_HOST_PORT`) y la API en `8000` (`API_HOST_PORT`), para no chocar con un PostgreSQL local; la red interna sigue usando `db:5432`.
- **Dependencias:** versiones exactas (`==`) para las dependencias directas en `requirements.txt`; `.dockerignore` evita copiar `.git`, `.env` y entornos virtuales a la imagen.
- **Restricciones de dominio en BD:** `ck_orders_status_valid` (`PENDING`, `CONFIRMED`) y `ck_users_role_valid` (`ADMIN`, `CUSTOMER`) desde la migración `0004_status_role_constraints`. Los ids de revisión de Alembic deben tener 32 caracteres o menos (`alembic_version.version_num` es `VARCHAR(32)`); hay una prueba que lo vigila.
- **Agregar ítems es transaccional:** `AddOrderItemUseCase` usa el `UnitOfWork` y lee el pedido con `FOR UPDATE`, igual que la confirmación; así no se puede agregar un producto a un pedido mientras se confirma, y dos agregados simultáneos se serializan (se suman las cantidades). Como red de seguridad, un `INSERT` duplicado que no pase por el bloqueo viola `uq_order_items_order_product` y se traduce a `ConcurrentModificationError` → `409`.
- **Configuración segura:** con `APP_ENV=production`, `Settings` rechaza un `JWT_SECRET_KEY` de ejemplo o de menos de 32 bytes y la API no arranca. Si `INITIAL_ADMIN_EMAIL` pertenece a un `CUSTOMER`, el arranque falla con un error explícito.
- **Reglas de confirmación solo en el dominio:** `Order.ensure_can_be_confirmed()` (RN-02, RN-05) la usan `Order.confirm()` y `ConfirmOrderUseCase`.
- **Decisiones de la feature 6:** ver `specs/06-review-hardening/spec.md` (D-01 a D-04).

## 4. Roadmap de Features y Progreso
| Feature | Estado | Artefactos SDD |
| :--- | :--- | :--- |
| `01-project-setup` | Completada | `specs/01-project-setup/{spec.md, plan.md, tasks.md}` |
| `02-auth-and-users` | Completada | `specs/02-auth-and-users/{spec.md, plan.md, tasks.md}` |
| `03-products-and-stock` | Completada | `specs/03-products-and-stock/{spec.md, plan.md, tasks.md}` |
| `04-orders-and-confirmation` | Completada | `specs/04-orders-and-confirmation/{spec.md, plan.md, tasks.md}` |
| `05-integration-and-delivery` | Completada | `specs/05-integration-and-delivery/{spec.md, plan.md, tasks.md}` |
| `06-review-hardening` | Completada | `specs/06-review-hardening/{spec.md, plan.md, tasks.md}` |

## 5. Restricciones Vigentes
- Prohibido versionar archivos `.env`, secretos, tokens o contraseñas reales.
- Prohibido importar frameworks u ORMs dentro de `app/domain/` o `app/application/`.
- Flujo obligatorio por feature: `spec.md` → `plan.md` → `tasks.md` → `Tests (RED)` → `Implementación (GREEN)` → `Refactor` → `Verificación`.
- Commits semánticos (Conventional Commits) y atómicos.

## 6. Última Verificación Realizada
- **14/12/2026 (Fase 7, cierre de la feature 6, sobre `main`):** Docker: **126 passed, 0 skipped** (incluye la prueba de concurrencia con dos hilos), `alembic current` = `0004_status_role_constraints (head)`; persistencia tras `docker compose down` → `up -d` correcta (pedido `CONFIRMED`, stock descontado, un único `ADMIN`); `docs/demo.ps1`: 29/29 pasos; sin secretos versionados. Local: **112 passed, 14 skipped**.
- **14/12/2026 (Fase 6 de la feature 6):** `docs/demo.ps1` contra la API en Docker: **29/29 pasos** con el código HTTP esperado.
- **14/12/2026 (Fase 5 de la feature 6):** Local: **112 passed, 13 skipped**; Docker contra PostgreSQL real: **125 passed** (0 skipped), 1 advertencia externa.
- **14/12/2026 (Fase 4 de la feature 6):** Local: **105 passed, 13 skipped**; Docker contra PostgreSQL real: **118 passed** (0 skipped), incluida la simulación de inserción concurrente sobre PostgreSQL.
- **07/12/2026 (Fase 3 de la feature 6):** `alembic current` = `0004_status_role_constraints (head)`; `downgrade -1` / `upgrade head` correctos. Local: **102 passed, 11 skipped**; Docker contra PostgreSQL real: **113 passed** (0 skipped).
- **07/12/2026 (Fase 2 de la feature 6):** pruebas divididas en una función por caso, con matrices de trazabilidad `CA → prueba`. Local: **99 passed, 5 skipped**; Docker contra PostgreSQL real: **104 passed** (0 skipped).
- **06/12/2026 (Fase 1 de la feature 6):** `docker compose up -d --build` con el `5432` del host ocupado → `db` publicado en `5433` y `api` en `8000`; imagen sin `.git` ni `.env` (con `tests/` y `alembic/`); `GET /health` → `200`; `alembic current` = `0003_create_orders_tables (head)`; `pytest` en contenedor: **49 passed**. Instalación local en Windows (Python 3.11) con `requirements.txt` fijado: **44 passed, 5 skipped**.
- **06/12/2026 (Fase 0 de la feature 6):** suite completa en Docker contra PostgreSQL real: **49 passed**; `alembic current` = `0003_create_orders_tables (head)`; `GET /health` → `200`.

Verificación anterior (cierre de la feature 5):
- `.venv\Scripts\python.exe -m pytest -q`: **44 passed, 5 skipped** (local; pruebas de Postgres se ejecutan en Docker).
- `docker compose exec -T api alembic current`: `0003_create_orders_tables (head)`.
- `docker compose exec -T api pytest -v`: **49 passed** en contenedor contra PostgreSQL real (0 skipped, 0 failed), incluyendo `test_e2e_postgres.py`.
- Persistencia real tras `docker compose down` → `docker compose up -d`: `PERSISTENCE_AFTER_DOWN_UP_OK` (stock, pedido confirmado y `ADMIN` único preservados).
- `git status -s`: sin `.env`, `.venv` ni secretos rastreados.

## 7. Próximo Paso
- Ensayar la demo en la laptop de la presentación: `docker compose up -d --build`, luego `powershell -ExecutionPolicy Bypass -File docs/demo.ps1` y `docker compose exec -T api pytest -v`.
- Preparar la defensa individual: cada integrante debe poder explicar cualquier parte (arquitectura hexagonal, `UnitOfWork` y `FOR UPDATE`, JWT y perfiles, migraciones, pruebas). El `README.md` (secciones 9 y 12) resume las decisiones defendibles.
- Entregar la URL del repositorio antes del 16/12/2026 23:59.
