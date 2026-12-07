# Plan Técnico — Feature 6: `06-review-hardening`

## 1. Flujo de Trabajo
- Una rama por fase (`chore/fase-1-...`, `test/...`, `fix/...`), Pull Request hacia `main` revisado por el otro integrante (D-04).
- Ciclo por cambio de comportamiento: commit `test:` (RED, prueba fallando) → commit `feat:`/`fix:` (GREEN) → commit `refactor:` cuando aplique.
- Al cerrar cada fase: actualizar `tasks.md`, `memory.md` y `docs/PROMPTS.md`.

## 2. Diseño por Fase

### Fase 1 — Higiene de repositorio y contenedores (H-03, H-04, H-05, H-06)
- `memory.md`: rama `main`, remoto `origin`, feature 6 en curso, última verificación real (49 passed en Docker el 06/12/2026).
- `.dockerignore`: excluir `.git`, `.env`, `.env.*` (excepto `.env.example`), `.venv`, `venv`, `__pycache__`, `*.pyc`, `.pytest_cache`, `.idea`, `.vscode`. **No** excluir `tests/` ni `alembic/` (el README ejecuta `pytest` dentro del contenedor).
- `docker-compose.yml`: puertos del host configurables — `"${POSTGRES_HOST_PORT:-5433}:5432"` y `"${API_HOST_PORT:-8000}:8000"`. La comunicación `api → db` sigue usando la red interna (`db:5432`), por lo que no cambia `DATABASE_URL`. Documentar ambas variables en `.env.example` y `README.md`.
- `requirements.txt`: fijar versiones exactas (`==`) tomadas de la imagen verificada (`pip freeze` dentro del contenedor `api`), conservando `pytest` y `httpx` (necesarios para la demo de pruebas).

### Fase 2 — Una prueba por caso (H-07)
- Dividir `tests/integration/api/test_orders_api.py`, `test_auth_api.py`, `test_products_api.py` y `tests/unit/application/test_orders_use_cases.py` en funciones independientes, con fixtures en `tests/conftest.py` (cliente de pruebas, cabeceras por perfil, producto base).
- Usar `pytest.mark.parametrize` para cantidades inválidas (`0`, `-1`).
- Añadir a cada `spec.md` (features 2–4) una sección "Matriz de Trazabilidad" `CA-xx → archivo::prueba`.
- Estas pruebas cubren comportamiento ya existente: se registran como `refactor(tests):`, no como ciclo RED.

### Fase 3 — Restricciones de estado (RF-01, D-02)
- **RED:** `tests/integration/persistence/test_db_constraints_postgres.py`: insertar `OrderModel(status="FOO")` y `UserModel(role="SUPERADMIN")` espera `IntegrityError`.
- **GREEN:** `alembic/versions/0004_status_role_constraints.py` (el nombre previsto `0004_add_status_and_role_constraints` tiene 36 caracteres y `alembic_version.version_num` es `VARCHAR(32)`; se acortó tras fallar el `upgrade` en PostgreSQL):
  - `op.create_check_constraint("ck_orders_status_valid", "orders", "status IN ('PENDING','CONFIRMED')")`
  - `op.create_check_constraint("ck_users_role_valid", "users", "role IN ('ADMIN','CUSTOMER')")`
  - `downgrade()` elimina ambas.
- Reflejar las restricciones en `__table_args__` de `OrderModel` y `UserModel` para mantener modelo y migración alineados.

### Fase 4 — Concurrencia en `AddOrderItemUseCase` (RF-02, RF-03)
- **Dominio:** nueva excepción `ConcurrentModificationError(DomainError)`.
- **Aplicación:** `AddOrderItemUseCase(uow: UnitOfWorkProtocol)`; dentro de `with self._uow:` → `orders.get_by_id(order_id, for_update=True)`, validaciones, `order.add_item(...)`, `orders.update(order)`, `commit()`.
- **Infraestructura:**
  - `SqlModelOrderRepository.update`: capturar `IntegrityError` en `flush()`/`commit()` y relanzar `ConcurrentModificationError`.
  - `exception_handlers.py`: `ConcurrentModificationError → 409`.
  - `dependencies.py`: `get_add_order_item_use_case` recibe `get_unit_of_work`.
- **Pruebas RED:**
  - Unitaria con un UnitOfWork falso que registra llamadas (`for_update=True`, `commit()` invocado).
  - API: repositorio falso que lanza `ConcurrentModificationError` → respuesta `409`.
- Ajustar `tests/integration/api/test_orders_api.py` (override de `get_unit_of_work` ya existe).

### Fase 5 — Refactor y configuración (RNF-03, RF-04, RF-05)
- `refactor:` mover imports al inicio en `domain/ports/repositories.py` y `persistence/mappers.py`.
- `refactor:` `ConfirmOrderUseCase` delega en `order.confirm()`; se conserva la verificación previa de estado y pedido vacío **antes** de bloquear productos solo si evita bloqueos innecesarios (documentar el motivo en el código).
- `Settings`: `model_validator` que, si `app_env == "production"`, exige `jwt_secret_key` distinto del ejemplo y de al menos 32 bytes; default de desarrollo ≥ 32 bytes. Prueba RED en `tests/unit/test_settings.py`.
- `EnsureInitialAdminUseCase`: si el usuario existe y `role != ADMIN`, lanzar `InvalidUserDataError` con mensaje explícito. Prueba RED en `tests/unit/application/test_ensure_initial_admin.py`.

### Fase 6 — Documentación (RNF-04, H-14, D-01, D-03)
- `README.md`: tabla de códigos HTTP; sección "Decisiones de diseño" (403 vs 404, stock validado al confirmar, perfil leído de BD y no del token, autorización en router + caso de uso, precio unitario capturado al agregar, `CHECK` vs tabla de estados); guion de demo con `curl` siguiendo la Sección 24; variables `POSTGRES_HOST_PORT`/`API_HOST_PORT`.
- `docs/PROMPTS.md`: registros de la revisión, el plan y cada fase con su modo.

### Fase 7 — Verificación final
- `docker compose down` → `docker compose up -d` (persistencia), `pytest -v` en contenedor (0 skipped), checklist de la Sección 21, ensayo de demo y preparación de la defensa individual.

## 3. Impacto en Migraciones y Contratos de API
- Nueva migración `0004` (solo agrega restricciones; datos existentes ya cumplen los valores válidos).
- Contrato HTTP: único cambio visible es `409` en `POST /orders/{id}/items` ante conflicto concurrente (antes `500`).
