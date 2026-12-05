# Plan Técnico — Feature 3: `03-products-and-stock`

## 1. Diseño por Capas
- **Dominio (`app/domain/`):**
  - `exceptions.py`: `InvalidProductDataError`, `ProductNotFoundError`, `InsufficientStockError`, `InvalidQuantityError`.
  - `entities/product.py`: Dataclass `Product(id: UUID, name: str, description: str | None, price: Decimal, available_stock: int, created_at: datetime)` con métodos `has_sufficient_stock(quantity)`, `decrease_stock(quantity)` y `update_stock(new_stock)`.
  - `ports/repositories.py`: `@runtime_checkable class ProductRepositoryProtocol(Protocol)` (`get_by_id(..., for_update=False)`, `list_all()`, `save()`, `update()`).

- **Aplicación (`app/application/`):**
  - `dtos/product_dtos.py`: `CreateProductInput`, `UpdateProductStockInput`, `ProductOutput`, `ProductStockOutput`.
  - `use_cases/products/`: `CreateProductUseCase`, `ListProductsUseCase`, `GetProductUseCase`, `GetProductStockUseCase`, `UpdateProductStockUseCase` (con verificación explícita de `UserRole.ADMIN` en aplicación para RN-08).

- **Infraestructura (`app/infrastructure/`):**
  - `persistence/models.py`: `ProductModel(SQLModel, table=True)` (`__tablename__ = "products"`, `Numeric(12, 2)`).
  - `persistence/mappers.py`: `product_model_to_domain`, `product_domain_to_model`.
  - `persistence/repositories/product_repository.py`: `SqlModelProductRepository` (soporta `for_update=True` con `.with_for_update()`).
  - `alembic/versions/0002_create_products_table.py`: Migración con `UUID` PK y `CheckConstraint`s.
  - `http/schemas/products.py`, `http/routers/products.py`, `http/exception_handlers.py`, `config/dependencies.py`, `app/main.py`.

## 2. Estrategia TDD (`RED -> GREEN -> REFACTOR`)
1. **RED:** Crear `tests/fakes/in_memory_products.py` y pruebas en `test_product_entity.py`, `test_products_use_cases.py`, `test_products_api.py`.
2. **GREEN:** Implementar dominio, aplicación, persistencia, migración y rutas HTTP hasta pasar todas las pruebas.
3. **REFACTOR + Verificación:** Añadir `test_product_repository_postgres.py`, ejecutar `pytest` local y dentro de Docker contra PostgreSQL real, y probar flujos HTTP en vivo.
