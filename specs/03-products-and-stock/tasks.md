# Tareas — Feature 3: `03-products-and-stock`

## Bloque 1: Especificación SDD
- [x] Crear `specs/03-products-and-stock/spec.md`.
- [x] Crear `specs/03-products-and-stock/plan.md`.
- [x] Crear `specs/03-products-and-stock/tasks.md`.

## Bloque 2: TDD RED — Fakes y Pruebas
- [x] Crear `tests/fakes/in_memory_products.py` (`InMemoryProductRepository`).
- [x] **RED:** Crear `tests/unit/domain/test_product_entity.py`.
- [x] **RED:** Crear `tests/unit/application/test_products_use_cases.py`.
- [x] **RED:** Crear `tests/integration/api/test_products_api.py`.
- [x] Ejecutar `pytest -v` y confirmar fase **RED**.

## Bloque 3: Dominio y Aplicación (Python Puro)
- [x] Extender `app/domain/exceptions.py` con excepciones de producto/stock/cantidad.
- [x] Implementar `app/domain/entities/product.py` y `ProductRepositoryProtocol` en `app/domain/ports/repositories.py`.
- [x] Implementar `app/application/dtos/product_dtos.py` y los 5 casos de uso en `app/application/use_cases/products/`.

## Bloque 4: Infraestructura — Persistencia, Alembic y HTTP
- [x] Extender `app/infrastructure/persistence/models.py` y `mappers.py` con `ProductModel`.
- [x] Implementar `app/infrastructure/persistence/repositories/product_repository.py`.
- [x] Crear migración `alembic/versions/0002_create_products_table.py`.
- [x] Implementar `app/infrastructure/http/schemas/products.py`, `routers/products.py`, actualizar `exception_handlers.py`, `dependencies.py` y `app/main.py`.
- [x] Ejecutar `pytest -v` local y confirmar fase **GREEN** (`36 passed`).

## Bloque 5: Persistencia PostgreSQL y Verificación Integral
- [x] Crear `tests/integration/persistence/test_product_repository_postgres.py`.
- [x] Ejecutar `docker compose up -d --build`.
- [x] Verificar `docker compose exec -T api alembic current` (`0002_create_products_table (head)`).
- [x] Verificar `docker compose exec -T api pytest -v` (`39 passed` contra PostgreSQL real).
- [x] Verificar flujos HTTP en vivo (`LIVE_PRODUCTS_SMOKE_OK`).

## Bloque 6: Cierre del Hito
- [x] Actualizar `specs/03-products-and-stock/tasks.md`, `memory.md` y `docs/PROMPTS.md`.
- [x] Verificar `git status -s` sin secretos ni `.env` rastreados.
