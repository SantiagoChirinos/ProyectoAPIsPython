# Registro de Prompts — API de Gestión de Pedidos y Stock

Este documento registra los prompts relevantes utilizados para dirigir al agente durante el desarrollo del proyecto, indicando el modo (`PLAN` / `BUILD`), el contexto, las decisiones tomadas y los artefactos afectados (conforme a la Sección 18 de `proyecto_final.pdf` y la Sección 5 de `AGENTS.md`).

---

## Registro 01 — Análisis del Proyecto y Plan Maestro
- **Fecha:** 2026-12-05
- **Modo:** `PLAN`
- **Feature / Contexto:** Planificación general del proyecto
- **Prompt:** *"Lee proyecto_final.pdf y genera los planes para poder cumplir con el proyecto siguiendo la arquitectura y las especificaciones planteadas"*
- **Decisiones / Resultado:**
  - Definición de Arquitectura Hexagonal estricta (`domain/`, `application/`, `infrastructure/`) con puertos `typing.Protocol` y aislamiento total de SQLModel.
  - Definición del modelo de datos 100 % UUID, contratos REST completos, separación AuthN/AuthZ y hoja de ruta incremental en 5 features (`01-project-setup` a `05-integration-and-delivery`).
- **Artefactos afectados:** Plan Maestro presentado para revisión.

## Registro 02 — Confirmación de Decisiones y Generación de SDD Feature 1
- **Fecha:** 2026-12-05
- **Modo:** `PLAN` → `BUILD` (documentación)
- **Feature / Contexto:** `01-project-setup` y trazabilidad inicial
- **Prompt:** *"Sobre las confirmaciones: 1. Me parece bien la opción A. 2. Vamos a usar mejor PyJWT y argon2. 3. Pon de integrantes a 'Alejandra Teixeira' y a mí ('Santiago Chirinos')."*
- **Decisiones / Resultado:**
  - Se adopta flujo SDD estrictamente incremental (Opción A: una feature a la vez).
  - Se seleccionan `PyJWT` y `argon2-cffi` como librerías de seguridad aisladas tras puertos `Protocol`.
  - Se confirman `GET /products/{id}/stock` y `PATCH /products/{id}/stock` exclusivos para `ADMIN`.
  - Se inicializa `memory.md`, `docs/PROMPTS.md` y los tres documentos SDD de la Feature 1.
- **Artefactos afectados:**
  - `memory.md`
  - `docs/PROMPTS.md`
  - `specs/01-project-setup/spec.md`
  - `specs/01-project-setup/plan.md`
  - `specs/01-project-setup/tasks.md`

## Registro 03 — Implementación Local de Feature 1 (`01-project-setup`)
- **Fecha:** 2026-12-05
- **Modo:** `BUILD`
- **Feature / Contexto:** `01-project-setup`
- **Prompt:** *"Me parece bien, empecemos con el primer feature /goal sigue hasta haber completado totalmente el feature"*
- **Decisiones / Resultado:**
  - Se creó `.gitignore`, `.env.example`, `requirements.txt`, `pytest.ini` y el entorno virtual `.venv`.
  - Se implementó el esqueleto de Arquitectura Hexagonal (`app/domain`, `app/application`, `app/infrastructure`), `Settings`, `database.py`, `GET /health`, `alembic.ini`/`alembic/env.py`, `Dockerfile` y `docker-compose.yml`.
  - Ciclo TDD (`RED -> GREEN`): `6 passed` en `pytest -v` (local y dentro del contenedor `api`), `docker compose up -d --build` (`db` healthy, `api` Up), `GET /health` → `200 OK`, `alembic current` OK.
- **Artefactos afectados:**
  - `.gitignore`, `.env.example`, `requirements.txt`, `pytest.ini`, `Dockerfile`, `docker-compose.yml`, `alembic.ini`, `alembic/env.py`
  - `app/main.py`, `app/infrastructure/config/{settings.py, database.py}`, `app/infrastructure/http/routers/health.py`
  - `tests/unit/{test_settings.py, test_hexagonal_boundaries.py, test_alembic_config.py}`, `tests/integration/test_health.py`
  - `specs/01-project-setup/tasks.md`, `memory.md`, `docs/PROMPTS.md`

## Registro 04 — Implementación Completa de Feature 2 (`02-auth-and-users`)
- **Fecha:** 2026-12-05
- **Modo:** `PLAN` → `BUILD`
- **Feature / Contexto:** `02-auth-and-users`
- **Prompt:** *"Ahora vamos con la feature 2 /goal no pares haste que esta esté lista"*
- **Decisiones / Resultado:**
  - Documentación SDD creada en `specs/02-auth-and-users/{spec.md, plan.md, tasks.md}`.
  - Ciclo TDD (`RED -> GREEN`): dominio puro (`User`, `UserRole`, excepciones, `Protocol` ports), casos de uso (`RegisterCustomerUseCase`, `AuthenticateUserUseCase`, `EnsureInitialAdminUseCase`), adaptadores (`Argon2PasswordHasher`, `JwtTokenService`, `SqlModelUserRepository`), migración `0001_create_users_table`, rutas `/auth/register`, `/auth/token`, `/auth/me`, separación AuthN (`401`) vs AuthZ (`403`) y bootstrap idempotente de `ADMIN` en `lifespan`.
  - Verificación completa: `27 passed` en Docker contra PostgreSQL real, `alembic current` en `0001_create_users_table (head)`, y pruebas HTTP en vivo exitosas (`LIVE_HTTP_SMOKE_OK`).
- **Artefactos afectados:**
  - `specs/02-auth-and-users/{spec.md, plan.md, tasks.md}`
  - `app/domain/{enums.py, exceptions.py, entities/user.py, ports/repositories.py, ports/security.py}`
  - `app/application/{dtos/auth_dtos.py, use_cases/auth/register_customer.py, use_cases/auth/authenticate_user.py, use_cases/auth/ensure_initial_admin.py}`
  - `app/infrastructure/{security/*, persistence/*, config/dependencies.py, http/*}`, `app/main.py`, `alembic/env.py`, `alembic/versions/0001_create_users_table.py`, `Dockerfile`
  - `tests/fakes/in_memory_auth.py`, `tests/unit/**`, `tests/integration/**`
  - `memory.md`, `docs/PROMPTS.md`

## Registro 05 — Implementación Completa de Feature 3 (`03-products-and-stock`)
- **Fecha:** 2026-12-05
- **Modo:** `PLAN` → `BUILD`
- **Feature / Contexto:** `03-products-and-stock`
- **Prompt:** *"Ahora vamos con el feature 3 /goal No pares hasta que el tercer feature esté totalmente listo"*
- **Decisiones / Resultado:**
  - Documentación SDD creada en `specs/03-products-and-stock/{spec.md, plan.md, tasks.md}`.
  - Ciclo TDD (`RED -> GREEN`): entidad pura `Product` (`Decimal`, invariantes de precio/stock), `ProductRepositoryProtocol`, 5 casos de uso con RN-08, `ProductModel` aislado, `SqlModelProductRepository` (con soporte `for_update`), migración `0002_create_products_table`, y endpoints `POST /products`, `GET /products`, `GET /products/{id}`, `GET /products/{id}/stock`, `PATCH /products/{id}/stock`.
  - Verificación completa: `39 passed` en Docker contra PostgreSQL real, `alembic current` en `0002_create_products_table (head)`, y smoke test HTTP en vivo (`LIVE_PRODUCTS_SMOKE_OK`).
- **Artefactos afectados:**
  - `specs/03-products-and-stock/{spec.md, plan.md, tasks.md}`
  - `app/domain/{exceptions.py, entities/product.py, ports/repositories.py}`
  - `app/application/{dtos/product_dtos.py, use_cases/products/*}`
  - `app/infrastructure/{persistence/*, http/schemas/products.py, http/routers/products.py, http/exception_handlers.py, config/dependencies.py}`, `app/main.py`, `alembic/versions/0002_create_products_table.py`
  - `tests/fakes/in_memory_products.py`, `tests/unit/**`, `tests/integration/**`
  - `memory.md`, `docs/PROMPTS.md`

## Registro 06 — Implementación Completa de Feature 4 (`04-orders-and-confirmation`)
- **Fecha:** 2026-12-05
- **Modo:** `PLAN` → `BUILD`
- **Feature / Contexto:** `04-orders-and-confirmation`
- **Prompt:** *"Ahora vamos con el cuarto feature /goal No pares hasta que el cuarto feature esté totalmente implementado"*
- **Decisiones / Resultado:**
  - Documentación SDD creada en `specs/04-orders-and-confirmation/{spec.md, plan.md, tasks.md}`.
  - Ciclo TDD (`RED -> GREEN`): entidades puras `Order` y `OrderItem`, `OrderStatus`, `OrderRepositoryProtocol`, `UnitOfWorkProtocol`, 5 casos de uso cumpliendo RN-01..RN-07, `OrderModel`/`OrderItemModel` aislados, `SqlModelOrderRepository`, `SqlModelUnitOfWork` (transacción atómica con `SELECT ... FOR UPDATE`), migración `0003_create_orders_tables` y endpoints `/orders`, `/orders/{id}`, `/orders/{id}/items`, `/orders/{id}/confirm`.
  - Verificación completa: `48 passed` en Docker contra PostgreSQL real (incluyendo rollback atómico), `alembic current` en `0003_create_orders_tables (head)`, y smoke test HTTP E2E (`LIVE_ORDERS_SMOKE_OK`).
- **Artefactos afectados:**
  - `specs/04-orders-and-confirmation/{spec.md, plan.md, tasks.md}`
  - `app/domain/{enums.py, exceptions.py, entities/order.py, ports/repositories.py, ports/unit_of_work.py}`
  - `app/application/{dtos/order_dtos.py, use_cases/orders/*}`
  - `app/infrastructure/{persistence/*, http/schemas/orders.py, http/routers/orders.py, http/exception_handlers.py, config/dependencies.py}`, `app/main.py`, `alembic/versions/0003_create_orders_tables.py`
  - `tests/fakes/in_memory_orders.py`, `tests/unit/**`, `tests/integration/**`
  - `memory.md`, `docs/PROMPTS.md`

## Registro 07 — Implementación Completa de Feature 5 (`05-integration-and-delivery`)
- **Fecha:** 2026-12-05
- **Modo:** `PLAN` → `BUILD`
- **Feature / Contexto:** `05-integration-and-delivery`
- **Prompt:** *"Ahora vamos con la quinta feature. /goal no pares hasta que esté totalmente implementada"*
- **Decisiones / Resultado:**
  - Documentación SDD creada en `specs/05-integration-and-delivery/{spec.md, plan.md, tasks.md}`.
  - Prueba E2E HTTP real (`tests/integration/api/test_e2e_postgres.py`) ejecutada sin fakes contra PostgreSQL (`49 passed`, 0 skipped).
  - Persistencia verificada tras `docker compose down` → `docker compose up -d` (`PERSISTENCE_AFTER_DOWN_UP_OK`).
  - `README.md` redactado con los 11 apartados obligatorios de la Sección 23 y auditoría de repositorio sin secretos.
- **Artefactos afectados:**
  - `specs/05-integration-and-delivery/{spec.md, plan.md, tasks.md}`
  - `tests/integration/api/test_e2e_postgres.py`, `README.md`, `memory.md`, `docs/PROMPTS.md`

## Registro 08 — Revisión Integral del Repositorio
- **Fecha:** 2026-12-06
- **Modo:** `PLAN` (solo lectura)
- **Feature / Contexto:** Revisión del repositorio frente al enunciado del proyecto final
- **Prompt:** *"Este MD explica todo lo que nos están pidiendo para el proyecto [...]. Dime qué tal lo ves, dame tu opinión, ve si encuentras algunos errores, qué le puede faltar. Dame tu feedback, quiero que lo revises."*
- **Decisiones / Resultado:**
  - Lectura completa de dominio, aplicación, infraestructura, migraciones, Docker, pruebas y documentación; ejecución local de pruebas (`44 passed, 5 skipped`).
  - Hallazgos H-01..H-14 (evidencia de proceso en Git, estados sin restricción en BD, `memory.md` inconsistente, falta de `.dockerignore`, pruebas monolíticas, condición de carrera en `AddOrderItemUseCase`, entre otros).
- **Artefactos afectados:** Ninguno (solo análisis).

## Registro 09 — Plan de Corrección Post-Revisión
- **Fecha:** 2026-12-06
- **Modo:** `PLAN`
- **Feature / Contexto:** `06-review-hardening`
- **Prompt:** *"Hazme un plan de lo que deberíamos hacer con respecto a tu revisión del repo y con el conocimiento que tienes de cómo tiene que ser el proyecto."*
- **Decisiones / Resultado:**
  - Plan en 8 fases (0–7) con ciclos `test:` → `feat:/fix:` → `refactor:` y trabajo en ramas con Pull Request.
  - Decisiones aprobadas por el equipo: mantener `403` para pedidos ajenos (D-01), restricciones `CHECK` para estados/perfiles (D-02), `400` reglas de negocio / `422` formato (D-03), ramas + PR sin reescribir historial (D-04).
- **Artefactos afectados:** Plan presentado para aprobación.

## Registro 10 — Fase 0: Verificación y Especificación SDD
- **Fecha:** 2026-12-06
- **Modo:** `BUILD`
- **Feature / Contexto:** `06-review-hardening` — Fase 0
- **Prompt:** *"Aprobado con tus recomendaciones, empieza por la Fase 0"*
- **Decisiones / Resultado:**
  - Suite completa en Docker contra PostgreSQL real: `49 passed`; `alembic current` = `0003_create_orders_tables (head)`.
  - Nuevo hallazgo H-05: el puerto `5432` del host ya estaba ocupado en la laptop de demo (PostgreSQL local y otro contenedor), lo que impide `docker compose up` con la configuración actual.
  - Repositorio GitHub público; la cuenta `ALEJANDRATEIXEIRA` tiene permiso de escritura (verificado con `git push --dry-run`).
- **Artefactos afectados:**
  - `specs/06-review-hardening/{spec.md, plan.md, tasks.md}`
  - `docs/PROMPTS.md`

## Registro 11 — Fase 1: Higiene de Repositorio y Contenedores
- **Fecha:** 2026-12-06
- **Modo:** `BUILD`
- **Feature / Contexto:** `06-review-hardening` — Fase 1
- **Prompt:** *"sí, sigue con la Fase 1"*
- **Decisiones / Resultado:**
  - `.dockerignore` excluye `.git`, `.env`/`.env.*` (salvo `.env.example`), entornos virtuales y cachés; conserva `tests/` y `alembic/`.
  - Puertos del host configurables (`POSTGRES_HOST_PORT`, por defecto `5433`; `API_HOST_PORT`, por defecto `8000`); la red interna `api → db` sigue en `db:5432`, por lo que `DATABASE_URL` no cambia.
  - `requirements.txt` con `==` solo en dependencias directas (versiones de la imagen verificada). No se congelan las transitivas porque `pip freeze` incluye `uvloop`, que no se instala en Windows.
  - `memory.md` corregido con el repositorio, rama y estado reales.
  - Verificación CA-06 en Docker con el `5432` ocupado: `49 passed`, `/health` → `200`, imagen sin `.git` ni `.env`.
- **Artefactos afectados:**
  - `.dockerignore`, `docker-compose.yml`, `.env.example`, `README.md`, `requirements.txt`, `memory.md`
  - `specs/06-review-hardening/tasks.md`, `docs/PROMPTS.md`

## Registro 12 — Fase 2: Una Prueba por Caso
- **Fecha:** 2026-12-07
- **Modo:** `BUILD`
- **Feature / Contexto:** `06-review-hardening` — Fase 2
- **Prompt:** *"sigamos con la fase 2"*
- **Decisiones / Resultado:**
  - Las pruebas monolíticas de auth, productos y pedidos (API y casos de uso) se dividen en una función por caso con nombre descriptivo; un fallo ya no oculta los casos siguientes.
  - Fixtures por nivel: `tests/integration/api/conftest.py` (cliente FastAPI con repositorios en memoria, alcance `function`, hashes Argon2 calculados una vez por sesión) y `tests/unit/application/conftest.py` (solo fakes, sin frameworks).
  - Antes de borrar cada prueba antigua se comprobó que todas sus aserciones quedaran cubiertas; se añadieron los casos de los CA que faltaban (ver `tasks.md`). Ninguno reveló un defecto: el comportamiento ya cumplía los criterios.
  - Matrices de trazabilidad `CA → prueba` en `specs/02`, `03` y `04`, y cobertura de la Sección 16 en `specs/06-review-hardening/spec.md`.
  - Verificación: local `99 passed, 5 skipped`; Docker `104 passed`.
- **Artefactos afectados:**
  - `tests/integration/api/{conftest.py, test_auth_api.py, test_products_api.py, test_orders_api.py}`
  - `tests/unit/application/{conftest.py, test_orders_use_cases.py}`
  - `specs/0{2,3,4}-*/spec.md`, `specs/06-review-hardening/{spec.md, tasks.md}`, `memory.md`, `docs/PROMPTS.md`

## Registro 13 — Fase 3: Restricciones de Estado y Perfil en PostgreSQL
- **Fecha:** 2026-12-07
- **Modo:** `BUILD`
- **Feature / Contexto:** `06-review-hardening` — Fase 3 (RF-01, D-02)
- **Prompt:** *"si sigue , cuando termine subelo y al final hazme un mensaje explicando lo que revisamo que estaba en el repo , y los cambios o cosas que hemos hecho"*
- **Decisiones / Resultado:**
  - **RED:** pruebas contra PostgreSQL real (`status='FOO'` y `role='SUPERADMIN'` deben lanzar `IntegrityError`; los valores válidos del dominio deben aceptarse) y prueba unitaria de los modelos. Fallaron con `DID NOT RAISE`.
  - **GREEN:** migración `0004_status_role_constraints` con `ck_orders_status_valid` y `ck_users_role_valid`; los modelos SQLModel declaran las mismas restricciones generadas desde `OrderStatus` y `UserRole`.
  - Hallazgo: el id de revisión previsto tenía 36 caracteres y `alembic_version.version_num` es `VARCHAR(32)`; la API no arrancaba. PostgreSQL revirtió la migración (DDL transaccional). Se acortó el id y se añadió una prueba de regresión sobre la longitud de los ids.
  - Verificación: `downgrade`/`upgrade` correctos; local `102 passed, 11 skipped`; Docker `113 passed`.
- **Artefactos afectados:**
  - `alembic/versions/0004_status_role_constraints.py`, `app/infrastructure/persistence/models.py`
  - `tests/integration/persistence/test_db_constraints_postgres.py`, `tests/unit/infrastructure/test_persistence_models.py`, `tests/unit/test_alembic_config.py`
  - `specs/06-review-hardening/{plan.md, tasks.md}`, `memory.md`, `docs/PROMPTS.md`

## Registro 14 — Fusión en `main` y Fase 4: Concurrencia al Agregar Ítems
- **Fecha:** 2026-12-14
- **Modo:** `BUILD`
- **Feature / Contexto:** `06-review-hardening` — Fase 4 (RF-02, RF-03; hallazgos H-08 y H-09)
- **Prompt:** *"hay que terminar todo lo que teniamos propuesto, entonces fusiona en el repo todo lo que todavia no esta fusionado y encargate de hacer lo que todavia falta"*
- **Decisiones / Resultado:**
  - Las ramas de las fases 0 a 3 se fusionan en `main` en orden con `--no-ff` (un merge commit por fase).
  - **RED:** pruebas unitarias (lectura con bloqueo y un solo `commit`), prueba API (`409`) y prueba sobre PostgreSQL que simula una lectura desactualizada seguida de un `INSERT` duplicado.
  - **GREEN:** `AddOrderItemUseCase` pasa a usar el `UnitOfWork` con `for_update=True`; el repositorio traduce únicamente la violación de `uq_order_items_order_product` a `ConcurrentModificationError` (`409`).
  - Verificación: local `105 passed, 13 skipped`; Docker `118 passed`.
- **Artefactos afectados:**
  - `app/domain/exceptions.py`, `app/application/use_cases/orders/add_order_item.py`
  - `app/infrastructure/persistence/repositories/order_repository.py`, `app/infrastructure/http/exception_handlers.py`, `app/infrastructure/config/dependencies.py`
  - `tests/fakes/in_memory_orders.py`, `tests/unit/application/test_orders_use_cases.py`, `tests/integration/api/test_orders_api.py`, `tests/integration/persistence/test_add_order_item_postgres.py`
  - `specs/06-review-hardening/tasks.md`, `memory.md`, `docs/PROMPTS.md`

## Registro 15 — Fase 5: Refactor y Configuración Segura
- **Fecha:** 2026-12-14
- **Modo:** `BUILD`
- **Feature / Contexto:** `06-review-hardening` — Fase 5 (RNF-03, RF-04, RF-05; hallazgos H-10 a H-13)
- **Prompt:** el mismo del Registro 14 (continuación).
- **Decisiones / Resultado:**
  - **RED:** pruebas de `Settings` en producción (valor de ejemplo, valor de desarrollo y secreto corto → error; secreto fuerte → aceptado), del `ADMIN` inicial con correo de `CUSTOMER` y de `Order.ensure_can_be_confirmed()`.
  - **GREEN:** `model_validator` en `Settings` (≥ 32 bytes, RFC 7518) y error explícito en `EnsureInitialAdminUseCase`.
  - **REFACTOR:** reglas RN-02/RN-05 solo en el dominio; imports al inicio de `repositories.py` y `mappers.py`; `alembic.ini` con `path_separator`.
  - Verificación: local `112 passed, 13 skipped`; Docker `125 passed`; advertencias de 108 a 1.
- **Artefactos afectados:**
  - `app/infrastructure/config/settings.py`, `.env.example`, `alembic.ini`
  - `app/application/use_cases/auth/ensure_initial_admin.py`, `app/application/use_cases/orders/confirm_order.py`, `app/domain/entities/order.py`
  - `app/domain/ports/repositories.py`, `app/infrastructure/persistence/mappers.py`
  - `tests/unit/test_settings.py`, `tests/unit/application/test_ensure_initial_admin.py`, `tests/unit/domain/test_order_entity.py`
  - `specs/06-review-hardening/tasks.md`, `memory.md`, `docs/PROMPTS.md`

## Registro 16 — Fase 6: Documentación y Guion de Demostración
- **Fecha:** 2026-12-14
- **Modo:** `BUILD`
- **Feature / Contexto:** `06-review-hardening` — Fase 6 (RNF-04; hallazgos H-01 y H-14; decisiones D-01 a D-03)
- **Prompt:** el mismo del Registro 14 (continuación).
- **Decisiones / Resultado:**
  - `README.md`: tabla de códigos HTTP, decisiones de diseño defendibles (403 vs 404, 400 vs 422 vs 409, perfil leído de la BD, autorización en dos capas, stock validado al confirmar, precio capturado al agregar, bloqueo al agregar ítems, `CHECK` frente a `ENUM`) y guion de demo.
  - `docs/demo.ps1`: recorre la Sección 24 con `Invoke-WebRequest` (Windows PowerShell 5.1 y PowerShell 7) y marca en verde/rojo cada código HTTP. Verificado: 29/29 pasos.
  - Se registra en `tasks.md` y `memory.md` que las ramas se fusionaron sin revisión en GitHub (desviación de D-04 por el plazo).
- **Artefactos afectados:**
  - `README.md`, `docs/demo.ps1`
  - `specs/06-review-hardening/tasks.md`, `memory.md`, `docs/PROMPTS.md`

## Registro 17 — Fase 7: Verificación Final
- **Fecha:** 2026-12-14
- **Modo:** `BUILD`
- **Feature / Contexto:** `06-review-hardening` — Fase 7
- **Prompt:** el mismo del Registro 14 (continuación).
- **Decisiones / Resultado:**
  - Sobre `main` con todas las fases fusionadas: Docker `125 passed, 0 skipped` (`126` tras el Registro 18); persistencia correcta tras `down` → `up -d`; `docs/demo.ps1` 29/29; sin secretos versionados.
  - Checklist de la Sección 21 completo en lo verificable; el ensayo de la demo y la defensa y la entrega de la URL quedan a cargo del equipo.
- **Artefactos afectados:**
  - `specs/06-review-hardening/tasks.md`, `memory.md`, `docs/PROMPTS.md`

## Registro 18 — Precisión sobre la Concurrencia al Agregar Ítems
- **Fecha:** 2026-12-14
- **Modo:** `BUILD`
- **Feature / Contexto:** `06-review-hardening` — revisión del cierre (H-08, H-09)
- **Prompt:** el mismo del Registro 14 (continuación; revisión antes de publicar).
- **Decisiones / Resultado:**
  - Se añade una prueba con dos hilos sobre PostgreSQL: con el bloqueo `FOR UPDATE`, la segunda petición espera y suma la cantidad (`200`). Quitando el bloqueo, la prueba falla con `ConcurrentModificationError`.
  - Se corrige la redacción del Registro 14, `README.md` y `memory.md`: el comportamiento normal es la serialización; el `409` es una red de seguridad ante un `INSERT` duplicado que no pase por el bloqueo.
  - `tasks.md`: la fusión sin revisión en GitHub fue a pedido de Alejandra Teixeira (no una decisión del equipo).
- **Artefactos afectados:**
  - `tests/integration/persistence/test_add_order_item_postgres.py`, `tests/integration/api/test_orders_api.py`
  - `README.md`, `memory.md`, `specs/06-review-hardening/tasks.md`, `docs/PROMPTS.md`
