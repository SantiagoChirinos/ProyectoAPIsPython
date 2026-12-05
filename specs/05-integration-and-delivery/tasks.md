# Tareas — Feature 5: `05-integration-and-delivery`

## Bloque 1: Especificación SDD
- [x] Crear `specs/05-integration-and-delivery/spec.md`.
- [x] Crear `specs/05-integration-and-delivery/plan.md`.
- [x] Crear `specs/05-integration-and-delivery/tasks.md`.

## Bloque 2: Prueba E2E Real y Documentación
- [x] Crear `tests/integration/api/test_e2e_postgres.py` (sin fakes ni `dependency_overrides`).
- [x] Redactar `README.md` completo con los 11 apartados obligatorios de la Sección 23.

## Bloque 3: Verificación Integral y Persistencia Docker
- [x] Reconstruir y levantar Docker Compose (`docker compose up -d --build`).
- [x] Ejecutar `docker compose exec -T api pytest -v` (`49 passed`, 0 skipped).
- [x] Verificar persistencia real tras `docker compose down` → `docker compose up -d` (`PERSISTENCE_AFTER_DOWN_UP_OK`) y limpiar datos de prueba.
- [x] Ejecutar `.venv\Scripts\python.exe -m pytest -q` localmente (`44 passed, 5 skipped`).
- [x] Auditar estructura del repositorio y `git status -s` (sin secretos ni `.env`).

## Bloque 4: Cierre Final
- [x] Actualizar `specs/05-integration-and-delivery/tasks.md`, `memory.md` y `docs/PROMPTS.md`.
