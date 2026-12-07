# Especificación — Feature 3: `03-products-and-stock`

## 1. Necesidad
Implementar la gestión del catálogo de productos y el control de disponibilidad de stock, permitiendo a los administradores (`ADMIN`) crear productos, consultar stock y actualizar inventario, y a los usuarios autenticados (`ADMIN` y `CUSTOMER`) consultar productos.

## 2. Alcance
### Incluye
- Entidad pura `Product` con identificador `UUID`, `name`, `description` (opcional), `price` (`Decimal > 0`), `available_stock` (`int >= 0`) y `created_at`.
- Puerto `ProductRepositoryProtocol` en `app/domain/ports/repositories.py`.
- Casos de uso: `CreateProductUseCase`, `ListProductsUseCase`, `GetProductUseCase`, `GetProductStockUseCase`, `UpdateProductStockUseCase`.
- Persistencia PostgreSQL con `ProductModel` (`SQLModel`, `table=True`) aislado en infraestructura y migración Alembic `0002_create_products_table`.
- Endpoints FastAPI: `POST /products`, `GET /products`, `GET /products/{id}`, `GET /products/{id}/stock`, `PATCH /products/{id}/stock`.

### Fuera de alcance
- Creación, edición y confirmación de pedidos (Feature 4: `04-orders-and-confirmation`).

## 3. Requisitos Funcionales y No Funcionales
- **RF-01 (Creación de productos — RN-08):** `POST /products` está restringido exclusivamente al perfil `ADMIN` (`403` para `CUSTOMER`, `401` sin autenticar). Crea el producto con `UUID`.
- **RF-02 (Consulta de catálogo):** `GET /products` y `GET /products/{id}` están disponibles para cualquier usuario autenticado (`ADMIN` o `CUSTOMER`). Retorna `404` si el UUID no existe.
- **RF-03 (Consulta de stock):** `GET /products/{id}/stock` está restringido exclusivamente a `ADMIN`.
- **RF-04 (Modificación directa de stock):** `PATCH /products/{id}/stock` está restringido exclusivamente a `ADMIN` (un `CUSTOMER` recibe `403 Forbidden`).
- **RF-05 (Invariantes de dominio):** `name` no puede estar vacío; `price` debe ser `> 0` (`Decimal` con 2 decimales); `available_stock` debe ser `>= 0`.
- **RF-06 (Persistencia UUID):** La tabla `products` usa `UUID` como clave primaria y restricciones `CHECK` en PostgreSQL (`price > 0`, `available_stock >= 0`).

## 4. Criterios de Aceptación
- **CA-01:** `POST /products` como `ADMIN` retorna `201` con `id` UUID; como `CUSTOMER` retorna `403`; sin token retorna `401`.
- **CA-02:** `POST /products` con `price <= 0` o `available_stock < 0` retorna `422`.
- **CA-03:** `GET /products` y `GET /products/{id}` funcionan para `ADMIN` y `CUSTOMER`, y retornan `404` para UUID inexistente.
- **CA-04:** `GET /products/{id}/stock` y `PATCH /products/{id}/stock` retornan `200` para `ADMIN` y `403` para `CUSTOMER`.

## 5. Trazabilidad
| Requisito | Referencia en `proyecto_final.pdf` |
| :--- | :--- |
| RF-01, RF-03, RF-04 | Secciones 6.1, 6.2 y 10 (RN-08) |
| RF-02, RF-05 | Sección 8 (Productos) |
| RF-06 | Secciones 7 (UUID) y 12 (Persistencia) |

## 6. Matriz de Trazabilidad (Criterio → Prueba)
| Criterio | Pruebas automatizadas |
| :--- | :--- |
| CA-01 | `tests/integration/api/test_products_api.py::test_admin_creates_product_returns_201`<br>`tests/integration/api/test_products_api.py::test_customer_cannot_create_product`<br>`tests/integration/api/test_products_api.py::test_unauthenticated_cannot_create_product`<br>`tests/unit/application/test_products_use_cases.py::test_create_product_allows_admin_and_rejects_customer` |
| CA-02 | `tests/integration/api/test_products_api.py::test_create_product_with_invalid_data_returns_422[price_zero|price_negative|stock_negative]` |
| CA-03 | `tests/integration/api/test_products_api.py::test_customer_can_list_products`<br>`tests/integration/api/test_products_api.py::test_customer_can_get_product_by_id`<br>`tests/integration/api/test_products_api.py::test_get_unknown_product_returns_404`<br>`tests/integration/api/test_products_api.py::test_unauthenticated_cannot_list_products` |
| CA-04 | `tests/integration/api/test_products_api.py::test_admin_can_query_stock`<br>`tests/integration/api/test_products_api.py::test_customer_cannot_query_stock`<br>`tests/integration/api/test_products_api.py::test_admin_can_update_stock`<br>`tests/integration/api/test_products_api.py::test_customer_cannot_update_stock` |
