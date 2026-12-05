# Plan Técnico — Feature 4: `04-orders-and-confirmation`

## 1. Diseño por Capas
- **Dominio (`app/domain/` — Python puro):**
  - `enums.py`: `OrderStatus(StrEnum)` (`PENDING`, `CONFIRMED`).
  - `exceptions.py`: `OrderNotFoundError`, `EmptyOrderError`, `OrderAlreadyConfirmedError`, `OrderOwnershipError`.
  - `entities/order.py`: Dataclasses `OrderItem` y `Order` con lógica pura para `add_item`, `recalculate_total`, `confirm`, `ensure_owned_by`.
  - `ports/repositories.py`: `@runtime_checkable class OrderRepositoryProtocol(Protocol)`.
  - `ports/unit_of_work.py`: `@runtime_checkable class UnitOfWorkProtocol(Protocol)`.

- **Aplicación (`app/application/` — Python puro):**
  - `dtos/order_dtos.py`: `AddOrderItemInput`, `OrderItemOutput`, `OrderOutput`, `order_to_output`.
  - `use_cases/orders/`: `CreateOrderUseCase`, `AddOrderItemUseCase`, `ConfirmOrderUseCase(uow: UnitOfWorkProtocol)`, `GetOrderUseCase`, `ListOrdersUseCase`.

- **Infraestructura (`app/infrastructure/`):**
  - `persistence/models.py`: `OrderModel` y `OrderItemModel` con UUID PK/FK y `UniqueConstraint("order_id", "product_id")`.
  - `persistence/repositories/product_repository.py`: soporte `auto_commit: bool = True`.
  - `persistence/repositories/order_repository.py`: `SqlModelOrderRepository(..., auto_commit: bool = True)`.
  - `persistence/unit_of_work.py`: `SqlModelUnitOfWork` con `auto_commit=False` y rollback automático ante excepciones.
  - `alembic/versions/0003_create_orders_tables.py`: migración de `orders` y `order_items`.
  - `http/schemas/orders.py`, `http/routers/orders.py`, `http/exception_handlers.py`, `config/dependencies.py`, `app/main.py`.

## 2. Estrategia TDD (`RED -> GREEN -> REFACTOR`)
1. **RED:** Crear `tests/fakes/in_memory_orders.py` (con `InMemoryUnitOfWork` capaz de hacer rollback) y pruebas en `test_order_entity.py`, `test_orders_use_cases.py`, `test_orders_api.py`.
2. **GREEN:** Implementar dominio, aplicación, persistencia/UoW, migración y rutas HTTP.
3. **REFACTOR + Verificación:** Añadir `test_order_repository_postgres.py` (probando commit y rollback atómico en PostgreSQL real), ejecutar `pytest` local y en Docker, y validar flujos HTTP en vivo.
