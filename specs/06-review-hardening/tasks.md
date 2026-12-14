# Tareas — Feature 6: `06-review-hardening`

## Fase 0: Preparación (06/12/2026)
- [x] Levantar stack Docker aislado y ejecutar la suite completa: `49 passed` contra PostgreSQL real, `alembic current` = `0003_create_orders_tables (head)`, `GET /health` → `200`.
- [x] Verificar visibilidad del repositorio en GitHub: **público** (acceso del docente garantizado).
- [x] Verificar permiso de escritura de ambos integrantes: la cuenta `ALEJANDRATEIXEIRA` puede hacer push (comprobado con `git push --dry-run`).
- [x] Verificar identidad de commits en este repositorio: `ALEJANDRATEIXEIRA` con correo institucional UCAB.
- [x] Crear `specs/06-review-hardening/spec.md`.
- [x] Crear `specs/06-review-hardening/plan.md`.
- [x] Crear `specs/06-review-hardening/tasks.md`.
- [x] Registrar en `docs/PROMPTS.md` los prompts de revisión y planificación.

## Fase 1: Higiene de repositorio y contenedores (06/12/2026)
- [x] Corregir `memory.md` (rama, remoto, estado y próximo paso reales).
- [x] Crear `.dockerignore` (sin excluir `tests/` ni `alembic/`).
- [x] Hacer configurables los puertos del host en `docker-compose.yml` y documentarlos en `.env.example`.
- [x] Fijar versiones exactas en `requirements.txt` (solo dependencias directas, tomadas de `pip freeze` de la imagen; no se congelan las transitivas porque incluyen paquetes exclusivos de Linux como `uvloop` que romperían la instalación local en Windows).
- [x] Verificar CA-06: `docker compose up -d --build` con el `5432` del host ocupado → `db` en `5433`, `api` en `8000`; `/app` sin `.git` ni `.env` (con `tests/` y `alembic/` presentes); `GET /health` → `200`; `alembic current` = `0003 (head)`; `pytest` en contenedor: `49 passed`.

## Fase 2: Una prueba por caso de la Sección 16 (07/12/2026)
- [x] Extraer fixtures compartidas: `tests/integration/api/conftest.py` (cliente, usuarios sembrados, cabeceras por perfil, creación de productos y pedidos) y `tests/unit/application/conftest.py` (solo fakes en memoria, para que las pruebas unitarias no carguen FastAPI ni SQLModel).
- [x] Dividir pruebas de auth, productos y pedidos (API y casos de uso) en una función por caso; se conservan todas las aserciones anteriores.
- [x] Cubrir casos de los CA que no tenían prueba: `ADMIN` → `200` en ruta solo-admin, `ADMIN` → `403` en ruta solo-cliente, correo desconocido → `401`, `price` negativo y `available_stock` negativo → `422`, stock intacto en **todos** los productos al fallar la confirmación (API con dos productos), confirmar/agregar ítems en pedido ajeno sin efectos.
- [x] Añadir matriz de trazabilidad `CA → prueba` en los `spec.md` de las features 2–4 y la cobertura de la Sección 16 en este `spec.md` (CA-07).
- [x] Ejecutar `pytest` local (`99 passed, 5 skipped`) y en Docker (`104 passed`, 0 skipped).

## Fase 3: Restricciones de estado (07/12/2026)
- [x] **RED:** `tests/integration/persistence/test_db_constraints_postgres.py` (status `FOO` y role `SUPERADMIN` → `IntegrityError`; todos los valores válidos del dominio se aceptan) y `tests/unit/infrastructure/test_persistence_models.py` (los modelos declaran las restricciones). Falló por la razón esperada: `DID NOT RAISE IntegrityError`.
- [x] **GREEN:** migración `0004_status_role_constraints` + `__table_args__` en `OrderModel` y `UserModel` (valores generados desde los enums del dominio; la migración usa literales fijos, como corresponde a una foto del esquema).
- [x] Hallazgo durante GREEN: el id `0004_add_status_and_role_constraints` (36 caracteres) no cabe en `alembic_version.version_num` (`VARCHAR(32)`) y la API no arrancaba. PostgreSQL revirtió la migración completa (DDL transaccional). Se acortó el id y se añadió la prueba `test_alembic_revision_ids_fit_in_version_table`.
- [x] Verificar `alembic current` = `0004_status_role_constraints (head)`, `downgrade -1` elimina ambas restricciones y `upgrade head` las recrea sobre una base con datos. Suite: local `102 passed, 11 skipped`; Docker `113 passed`.

## Fase 4: Concurrencia al agregar ítems (14/12/2026)
- [x] **RED:** prueba unitaria (`for_update=True` + `commit()` vía UnitOfWork): `test_add_item_locks_the_order_and_commits_in_one_transaction` y `test_add_item_does_not_commit_when_a_rule_fails`. Los fakes registran las lecturas con bloqueo (`locked_reads`) y los `commits`.
- [x] **RED:** prueba API (`ConcurrentModificationError` → `409`): `test_add_item_concurrent_conflict_returns_409`; y prueba sobre PostgreSQL real (`test_add_order_item_postgres.py`) que simula una lectura desactualizada y un segundo `INSERT` del mismo producto. Falló por la razón esperada: la excepción no existía.
- [x] **GREEN:** `ConcurrentModificationError`, `AddOrderItemUseCase(uow)` con `for_update=True`, el repositorio traduce solo la violación de `uq_order_items_order_product` (otras `IntegrityError` se relanzan), handler `409` y wiring con `get_unit_of_work`.
- [x] Verificar suite completa en Docker: `118 passed` (0 skipped); local `105 passed, 13 skipped`.
- [x] Prueba adicional con dos hilos sobre PostgreSQL (`test_concurrent_add_item_waits_for_the_order_lock_and_accumulates`): la segunda petición espera el bloqueo y suma la cantidad. Sin `for_update=True` la misma prueba falla con `ConcurrentModificationError`, lo que confirma que el `409` es la red de seguridad y la serialización es el comportamiento normal.

## Fase 5: Refactor y configuración (14/12/2026)
- [x] **REFACTOR:** imports al inicio en `repositories.py` y `mappers.py` (no queda ningún import a mitad de archivo en `app/`).
- [x] **REFACTOR:** eliminar duplicación de reglas en `ConfirmOrderUseCase`: RN-02 y RN-05 viven en `Order.ensure_can_be_confirmed()`, que usan `Order.confirm()` y el caso de uso (este la llama antes de bloquear productos para no tomar bloqueos innecesarios). RED previo: `test_ensure_can_be_confirmed_checks_rules_without_changing_state`.
- [x] **RED → GREEN:** validación de `JWT_SECRET_KEY` en producción (`model_validator` en `Settings`: distinto del valor de ejemplo y del de desarrollo, ≥ 32 bytes). El valor por defecto de desarrollo mide 41 bytes, lo que elimina el `InsecureKeyLengthWarning` de PyJWT.
- [x] **RED → GREEN:** error explícito si el correo del `ADMIN` inicial pertenece a un `CUSTOMER` (`InvalidUserDataError` que menciona `INITIAL_ADMIN_EMAIL`).
- [x] Extra: `alembic.ini` usa `path_separator` (elimina el `DeprecationWarning` de Alembic).
- [x] Verificación: local `112 passed, 13 skipped`; Docker `125 passed` (0 skipped), 1 advertencia externa (Starlette/httpx).

## Fase 6: Documentación (14/12/2026)
- [x] `README.md`: tabla de códigos HTTP (sección 12), decisiones de diseño ampliadas con D-01, D-02 y D-03 (sección 9), guion de demo (sección 13 + `docs/demo.ps1`, que comprueba el código de cada paso; probado: 29/29 pasos correctos contra la API en Docker), variables `POSTGRES_HOST_PORT`/`API_HOST_PORT` (ya en Fase 1) y nota de `JWT_SECRET_KEY` en producción. El ejemplo de login usa `curl.exe` (en Windows PowerShell 5.1 `curl` es un alias de `Invoke-WebRequest`).
- [x] `docs/PROMPTS.md` y `memory.md` actualizados.
- [x] H-01: el historial de las fases 2 a 5 muestra ciclos `test:` → `feat:`/`fix:` → `refactor:` y `PROMPTS.md` registra un prompt por fase. Queda fuera del alcance del agente la participación de ambos integrantes en el historial.
- Nota sobre D-04: las fases 0 a 3 se publicaron como ramas con PR (#1 y #2); a pedido de Alejandra Teixeira el 14/12/2026 (plazo de entrega), todas las ramas se fusionaron en `main` localmente con `--no-ff`, sin revisión previa en GitHub.

## Fase 7: Verificación final y entrega (14/12/2026)
- [x] Persistencia tras `docker compose down` → `up -d`: el pedido de la demo sigue `CONFIRMED` con total `81.00`, el stock descontado (Teclado 3, Mouse 2) y hay un único `ADMIN`.
- [x] `docker compose exec -T api pytest` al 100 %: **126 passed, 0 skipped**; `alembic current` = `0004_status_role_constraints (head)`. Local: `112 passed, 14 skipped`.
- [x] Checklist de la Sección 21 (parte verificable por el agente):
  - [x] Construcción correcta de la aplicación (`docker compose up -d --build`).
  - [x] Funcionamiento de PostgreSQL (migraciones, restricciones y persistencia).
  - [x] Ejecución correcta de las pruebas.
  - [x] Funcionamiento de OAuth2 y JWT (`docs/demo.ps1`, pasos 1 y 2).
  - [x] Funcionamiento de los perfiles `ADMIN` y `CUSTOMER`.
  - [x] Ausencia de secretos versionados (solo `.env.example`).
  - [x] Consistencia de la documentación (`README.md`, `memory.md`, `docs/PROMPTS.md`, `specs/`).
  - [x] Funcionamiento de las operaciones principales (`docs/demo.ps1`: 29/29 pasos).
  - [x] Repositorio público.
- [ ] Ensayo de demo (Sección 24) en la laptop de la demostración y simulacro de defensa individual — **a cargo de cada integrante**.
- [ ] Entrega de la URL antes del 16/12/2026 23:59 — **a cargo del equipo**.
