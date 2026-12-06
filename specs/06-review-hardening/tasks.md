# Tareas — Feature 6: `06-review-hardening`

## Fase 0: Preparación (06/12/2026)
- [x] Levantar stack Docker aislado y ejecutar la suite completa: `49 passed` contra PostgreSQL real, `alembic current` = `0003_create_orders_tables (head)`, `GET /health` → `200`.
- [x] Verificar visibilidad del repositorio en GitHub: **público** (acceso del docente garantizado).
- [ ] Agregar a la cuenta GitHub de Alejandra Teixeira como colaboradora con permiso de escritura (pendiente: solo puede hacerlo el dueño del repositorio).
- [ ] Verificar que el correo de Git de cada integrante esté asociado a su cuenta GitHub (para que los commits cuenten como participación).
- [x] Crear `specs/06-review-hardening/spec.md`.
- [x] Crear `specs/06-review-hardening/plan.md`.
- [x] Crear `specs/06-review-hardening/tasks.md`.
- [x] Registrar en `docs/PROMPTS.md` los prompts de revisión y planificación.

## Fase 1: Higiene de repositorio y contenedores
- [ ] Corregir `memory.md` (rama, remoto, estado y próximo paso reales).
- [ ] Crear `.dockerignore` (sin excluir `tests/` ni `alembic/`).
- [ ] Hacer configurables los puertos del host en `docker-compose.yml` y documentarlos en `.env.example`.
- [ ] Fijar versiones exactas en `requirements.txt`.
- [ ] Verificar CA-06 (`up` con 5432 ocupado; `/app` sin `.git` ni `.env`).

## Fase 2: Una prueba por caso de la Sección 16
- [ ] Extraer fixtures compartidas a `tests/conftest.py`.
- [ ] Dividir pruebas de auth, productos y pedidos en una función por caso.
- [ ] Añadir matriz de trazabilidad `CA → prueba` en los `spec.md` de las features 2–4.
- [ ] Ejecutar `pytest -v` local y en Docker (100 % verde).

## Fase 3: Restricciones de estado
- [ ] **RED:** `test_db_constraints_postgres.py` (status y role inválidos → `IntegrityError`).
- [ ] **GREEN:** migración `0004_add_status_and_role_constraints` + `__table_args__` en modelos.
- [ ] Verificar `alembic current` = `0004` y `downgrade`/`upgrade` sin errores.

## Fase 4: Concurrencia al agregar ítems
- [ ] **RED:** prueba unitaria (`for_update=True` + `commit()` vía UnitOfWork).
- [ ] **RED:** prueba API (`ConcurrentModificationError` → `409`).
- [ ] **GREEN:** `ConcurrentModificationError`, `AddOrderItemUseCase` con UnitOfWork, repositorio, handler y wiring.
- [ ] Verificar suite completa en Docker.

## Fase 5: Refactor y configuración
- [ ] **REFACTOR:** imports al inicio en `repositories.py` y `mappers.py`.
- [ ] **REFACTOR:** eliminar duplicación de reglas en `ConfirmOrderUseCase`.
- [ ] **RED → GREEN:** validación de `JWT_SECRET_KEY` en producción.
- [ ] **RED → GREEN:** error explícito si el correo del `ADMIN` inicial pertenece a un `CUSTOMER`.

## Fase 6: Documentación
- [ ] `README.md`: códigos HTTP, decisiones de diseño, guion de demo, nuevas variables.
- [ ] `docs/PROMPTS.md` y `memory.md` actualizados.

## Fase 7: Verificación final y entrega
- [ ] Persistencia tras `docker compose down` → `up -d`.
- [ ] `docker compose exec -T api pytest -v` al 100 % (0 skipped).
- [ ] Checklist de la Sección 21 completo.
- [ ] Ensayo de demo (Sección 24) y simulacro de defensa individual.
- [ ] Entrega de la URL antes del 16/12/2026 23:59.
