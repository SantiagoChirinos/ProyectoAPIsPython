# Especificación — Feature 4: `04-orders-and-confirmation`

## 1. Necesidad
Implementar la gestión completa de pedidos de clientes, incorporación de productos con cálculo exacto del total, consulta de pedidos por perfil, y confirmación atómica con verificación y descuento de inventario en PostgreSQL, cumpliendo todas las reglas de negocio obligatorias **RN-01 a RN-07**.

## 2. Alcance
### Incluye
- Entidades puras `Order` y `OrderItem` (ambas con `UUID`), `OrderStatus` (`PENDING`, `CONFIRMED`).
- Puertos `OrderRepositoryProtocol` y `UnitOfWorkProtocol` en `app/domain/ports/`.
- Casos de uso: `CreateOrderUseCase`, `AddOrderItemUseCase`, `ConfirmOrderUseCase`, `GetOrderUseCase`, `ListOrdersUseCase`.
- Persistencia PostgreSQL con `OrderModel` y `OrderItemModel` (`SQLModel`, `table=True`) aislados en infraestructura, `SqlModelOrderRepository`, `SqlModelUnitOfWork` (transacción atómica con `SELECT ... FOR UPDATE`), y migración Alembic `0003_create_orders_tables`.
- Endpoints FastAPI: `POST /orders`, `POST /orders/{id}/items`, `POST /orders/{id}/confirm`, `GET /orders`, `GET /orders/{id}`.

### Fuera de alcance
- Pasarelas de pago, facturación o envíos (Sección 27 de `proyecto_final.pdf`).

## 3. Requisitos Funcionales y Reglas de Negocio
- **RF-01 (Creación de pedido):** `POST /orders` (`CUSTOMER`) crea un pedido vacío en estado `PENDING`, `total = 0.00` y `UUID`.
- **RF-02 (Agregar ítems):** `POST /orders/{id}/items` (`CUSTOMER` propietario) agrega un producto y cantidad, acumulando si el producto ya está en el pedido `PENDING` y recalculando `total` (`Decimal`).
  - **RN-01:** Rechaza cantidades `<= 0` (`400`).
  - **RN-05:** Rechaza modificar pedidos ya `CONFIRMED` (`409`).
  - **RN-06:** Calcula `total = sum(unit_price * quantity)`.
  - **RN-07:** Rechaza modificar pedidos de otro cliente (`403`).
- **RF-03 (Confirmar pedido):** `POST /orders/{id}/confirm` (`CUSTOMER` propietario) confirma atómicamente el pedido mediante `UnitOfWorkProtocol`.
  - **RN-02:** Rechaza pedidos vacíos (`400`).
  - **RN-03:** Rechaza si algún producto no tiene stock suficiente (`409`), haciendo rollback sin descontar ningún producto.
  - **RN-04:** Descuenta del inventario la cantidad de cada producto.
  - **RN-05:** Rechaza re-confirmar un pedido ya `CONFIRMED` (`409`).
  - **RN-07:** Rechaza confirmar pedidos de otro cliente (`403`).
- **RF-04 (Consulta por ID):** `GET /orders/{id}` permite a `CUSTOMER` consultar solo sus propios pedidos (`403` si es de otro cliente — RN-07) y a `ADMIN` consultar cualquier pedido.
- **RF-05 (Listado de pedidos):** `GET /orders` retorna solo los pedidos propios para `CUSTOMER` y todos los pedidos registrados para `ADMIN`.
- **RF-06 (Persistencia UUID):** Tablas `orders` y `order_items` con claves primarias y foráneas `UUID`.

## 4. Criterios de Aceptación
- **CA-01:** `POST /orders` como `CUSTOMER` retorna `201`; como `ADMIN` retorna `403`.
- **CA-02:** `POST /orders/{id}/items` con cantidad `<= 0` retorna `400`; con cantidad válida recalcula el `total`.
- **CA-03:** `POST /orders/{id}/confirm` en pedido vacío retorna `400`.
- **CA-04:** `POST /orders/{id}/confirm` sin stock suficiente retorna `409` y mantiene intacto el stock de todos los productos.
- **CA-05:** `POST /orders/{id}/confirm` válido retorna `200` (`CONFIRMED`) y descuenta el stock exacto; re-confirmar retorna `409`.
- **CA-06:** Un `CUSTOMER` que intenta consultar, agregar ítems o confirmar un pedido ajeno recibe `403`.
- **CA-07:** `ADMIN` puede listar y consultar cualquier pedido en `GET /orders` y `GET /orders/{id}`.

## 5. Trazabilidad
| Requisito | Referencia en `proyecto_final.pdf` |
| :--- | :--- |
| RF-01..RF-05 | Secciones 6.1, 6.2, 9 (Pedidos) y 10 (RN-01 a RN-07) |
| RF-06 | Secciones 7 (UUID) y 12 (Persistencia) |
| CA-01..CA-07 | Sección 16 (Casos mínimos de TDD) |

## 6. Matriz de Trazabilidad (Criterio → Prueba)
| Criterio | Pruebas automatizadas |
| :--- | :--- |
| CA-01 | `tests/integration/api/test_orders_api.py::test_customer_creates_pending_order_with_zero_total`<br>`tests/integration/api/test_orders_api.py::test_admin_cannot_create_order`<br>`tests/integration/api/test_orders_api.py::test_unauthenticated_cannot_create_order`<br>`tests/unit/application/test_orders_use_cases.py::test_admin_cannot_create_order` |
| CA-02 | `tests/integration/api/test_orders_api.py::test_add_item_with_invalid_quantity_returns_400[zero|negative]`<br>`tests/integration/api/test_orders_api.py::test_add_item_calculates_total_from_price_and_quantity`<br>`tests/unit/application/test_orders_use_cases.py::test_add_item_rejects_non_positive_quantity[zero|negative]`<br>`tests/unit/application/test_orders_use_cases.py::test_add_item_calculates_total_from_price_and_quantity` |
| CA-03 | `tests/integration/api/test_orders_api.py::test_confirm_empty_order_returns_400`<br>`tests/unit/application/test_orders_use_cases.py::test_confirm_empty_order_raises_empty_order_error` |
| CA-04 | `tests/integration/api/test_orders_api.py::test_confirm_with_insufficient_stock_returns_409_and_keeps_all_stock`<br>`tests/unit/application/test_orders_use_cases.py::test_confirm_with_insufficient_stock_rolls_back_all_products`<br>`tests/integration/persistence/test_order_repository_postgres.py::test_confirm_order_atomic_rollback_and_commit_on_postgres` |
| CA-05 | `tests/integration/api/test_orders_api.py::test_confirm_valid_order_returns_confirmed_and_reduces_stock`<br>`tests/integration/api/test_orders_api.py::test_reconfirm_confirmed_order_returns_409_without_reducing_stock`<br>`tests/integration/api/test_orders_api.py::test_add_item_to_confirmed_order_returns_409`<br>`tests/unit/application/test_orders_use_cases.py::test_confirm_valid_order_reduces_stock_of_each_product`<br>`tests/unit/application/test_orders_use_cases.py::test_reconfirm_confirmed_order_raises_and_keeps_stock` |
| CA-06 | `tests/integration/api/test_orders_api.py::test_customer_cannot_read_another_customers_order`<br>`tests/integration/api/test_orders_api.py::test_customer_cannot_add_items_to_another_customers_order`<br>`tests/integration/api/test_orders_api.py::test_customer_cannot_confirm_another_customers_order`<br>`tests/integration/api/test_orders_api.py::test_customer_lists_only_own_orders`<br>`tests/unit/application/test_orders_use_cases.py::test_customer_cannot_read_another_customers_order` |
| CA-07 | `tests/integration/api/test_orders_api.py::test_admin_lists_all_orders`<br>`tests/integration/api/test_orders_api.py::test_admin_can_read_any_order`<br>`tests/unit/application/test_orders_use_cases.py::test_admin_can_read_and_list_any_order` |
