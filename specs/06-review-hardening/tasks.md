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

## Fase 5: Refactor y configuración (14/12/2026)
- [x] **REFACTOR:** imports al inicio en `repositories.py` y `mappers.py` (no queda ningún import a mitad de archivo en `app/`).
- [x] **REFACTOR:** eliminar duplicación de reglas en `ConfirmOrderUseCase`: RN-02 y RN-05 viven en `Order.ensure_can_be_confirmed()`, que usan `Order.confirm()` y el caso de uso (este la llama antes de bloquear productos para no tomar bloqueos innecesarios). RED previo: `test_ensure_can_be_confirmed_checks_rules_without_changing_state`.
- [x] **RED → GREEN:** validación de `JWT_SECRET_KEY` en producción (`model_validator` en `Settings`: distinto del valor de ejemplo y del de desarrollo, ≥ 32 bytes). El valor por defecto de desarrollo mide 41 bytes, lo que elimina el `InsecureKeyLengthWarning` de PyJWT.
- [x] **RED → GREEN:** error explícito si el correo del `ADMIN` inicial pertenece a un `CUSTOMER` (`InvalidUserDataError` que menciona `INITIAL_ADMIN_EMAIL`).
- [x] Extra: `alembic.ini` usa `path_separator` (elimina el `DeprecationWarning` de Alembic).
- [x] Verificación: local `112 passed, 13 skipped`; Docker `125 passed` (0 skipped), 1 advertencia externa (Starlette/httpx).

## Fase 6: Documentación
- [ ] `README.md`: códigos HTTP, decisiones de diseño, guion de demo, nuevas variables.
- [ ] `docs/PROMPTS.md` y `memory.md` actualizados.

## Fase 7: Verificación final y entrega
- [ ] Persistencia tras `docker compose down` → `up -d`.
- [ ] `docker compose exec -T api pytest -v` al 100 % (0 skipped).
- [ ] Checklist de la Sección 21 completo.
- [ ] Ensayo de demo (Sección 24) y simulacro de defensa individual.
- [ ] Entrega de la URL antes del 16/12/2026 23:59.
