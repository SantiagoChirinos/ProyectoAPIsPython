# Tareas — Feature 4: `04-orders-and-confirmation`

## Bloque 1: Especificación SDD
- [x] Crear `specs/04-orders-and-confirmation/spec.md`.
- [x] Crear `specs/04-orders-and-confirmation/plan.md`.
- [x] Crear `specs/04-orders-and-confirmation/tasks.md`.

## Bloque 2: TDD RED — Fakes y Pruebas
- [x] Crear `tests/fakes/in_memory_orders.py` (`InMemoryOrderRepository`, `InMemoryUnitOfWork`).
- [x] **RED:** Crear `tests/unit/domain/test_order_entity.py`.
- [x] **RED:** Crear `tests/unit/application/test_orders_use_cases.py`.
- [x] **RED:** Crear `tests/integration/api/test_orders_api.py`.
- [x] Ejecutar `pytest -v` y confirmar fase **RED**.

## Bloque 3: Dominio y Aplicación (Python Puro)
- [x] Extender `app/domain/enums.py` (`OrderStatus`) y `app/domain/exceptions.py`.
- [x] Implementar `app/domain/entities/order.py`, `OrderRepositoryProtocol` y `app/domain/ports/unit_of_work.py`.
- [x] Implementar `app/application/dtos/order_dtos.py` y los 5 casos de uso en `app/application/use_cases/orders/`.

## Bloque 4: Infraestructura — Persistencia, UoW, Alembic y HTTP
- [x] Extender `app/infrastructure/persistence/models.py` y `mappers.py` con `OrderModel` y `OrderItemModel`.
- [x] Actualizar `SqlModelProductRepository` (`auto_commit`), implementar `SqlModelOrderRepository` y `SqlModelUnitOfWork`.
- [x] Crear migración `alembic/versions/0003_create_orders_tables.py`.
- [x] Implementar `app/infrastructure/http/schemas/orders.py`, `routers/orders.py`, actualizar `exception_handlers.py`, `dependencies.py` y `app/main.py`.
- [x] Ejecutar `pytest -v` local y confirmar fase **GREEN** (`44 passed`).

## Bloque 5: Persistencia PostgreSQL y Verificación Integral
- [x] Crear `tests/integration/persistence/test_order_repository_postgres.py` (incluyendo rollback atómico real).
- [x] Ejecutar `docker compose up -d --build`.
- [x] Verificar `docker compose exec -T api alembic current` (`0003_create_orders_tables (head)`).
- [x] Verificar `docker compose exec -T api pytest -v` (`48 passed` contra PostgreSQL real).
- [x] Verificar flujo HTTP E2E en vivo (`LIVE_ORDERS_SMOKE_OK`).

## Bloque 6: Cierre del Hito
- [x] Actualizar `specs/04-orders-and-confirmation/tasks.md`, `memory.md` y `docs/PROMPTS.md`.
- [x] Verificar `git status -s` sin secretos ni `.env` rastreados.
