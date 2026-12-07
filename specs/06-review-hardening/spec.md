# Especificación — Feature 6: `06-review-hardening`

## 1. Necesidad
Tras completar las features 1 a 5 se realizó una revisión integral del repositorio contra el enunciado (`proyecto_final_api_de_gesti_n_de_pedidos_y_stock.md`). La solución cumple los requisitos funcionales y las reglas RN-01..RN-08, pero la revisión detectó brechas en: evidencia del proceso (SDD/TDD/Git), integridad de datos en PostgreSQL, concurrencia, contenerización, trazabilidad de pruebas y consistencia de la documentación. Esta feature corrige esas brechas antes de la entrega (16/12/2026), aplicando el mismo flujo SDD + TDD.

## 2. Hallazgos de la Revisión (origen de los requisitos)
| ID | Hallazgo | Severidad |
| :--- | :--- | :--- |
| H-01 | El historial Git no evidencia TDD (`feat:` antes de `test:`), no tiene commits `refactor:` ni participación de todos los integrantes; `PROMPTS.md` registra un único prompt por feature. | Alta |
| H-02 | `orders.status` y `users.role` son texto libre en PostgreSQL, sin restricción de valores válidos (Sección 12: "estados"). | Media |
| H-03 | `memory.md` es inconsistente con el repositorio (rama `master`, "pendiente primer commit", próximo paso obsoleto). | Media |
| H-04 | No existe `.dockerignore`: `COPY . .` incluye `.git` (verificado) y un `.env` local si existiera. | Media |
| H-05 | `docker-compose.yml` publica PostgreSQL fijo en el puerto `5432` del host; colisiona con instalaciones locales de PostgreSQL u otros contenedores (verificado el 06/12/2026 en la laptop de demo). | Media |
| H-06 | `requirements.txt` usa rangos de versiones; la build no es reproducible (ya aparecen advertencias de deprecación de Starlette). | Baja |
| H-07 | Las pruebas de pedidos/auth/productos están agrupadas en pocas funciones extensas; un fallo temprano oculta los siguientes y no hay trazabilidad explícita criterio → prueba. | Media |
| H-08 | `AddOrderItemUseCase` lee el pedido sin bloqueo: una adición concurrente con la confirmación puede añadir un ítem a un pedido ya `CONFIRMED` sin descontar stock. | Media |
| H-09 | Dos adiciones concurrentes del mismo producto violan `uq_order_items_order_product` y producen un `500` no controlado. | Baja |
| H-10 | Imports a mitad de archivo en `app/domain/ports/repositories.py` y `app/infrastructure/persistence/mappers.py`. | Baja |
| H-11 | `ConfirmOrderUseCase` duplica validaciones que ya pertenecen a `Order.confirm()`. | Baja |
| H-12 | El secreto JWT por defecto mide menos de 32 bytes y la aplicación arranca en producción con valores de ejemplo. | Baja |
| H-13 | Si el correo del `ADMIN` inicial ya existe con perfil `CUSTOMER`, el arranque continúa sin ningún `ADMIN`. | Baja |
| H-14 | El `README.md` no documenta la tabla de códigos HTTP, las decisiones de diseño defendibles ni un guion de demostración. | Baja |

## 3. Decisiones Aprobadas por el Equipo
- **D-01:** Se mantiene `403` (y no `404`) al acceder a un pedido de otro cliente; se justifica en el `README.md`.
- **D-02:** Los estados y perfiles válidos se garantizan con restricciones `CHECK` en PostgreSQL (no con enum nativo ni tabla de catálogo).
- **D-03:** Se mantiene `400` para violaciones de reglas de negocio y `422` para errores de formato/validación del request; se documenta.
- **D-04:** El trabajo se realiza en ramas con Pull Request revisado por el otro integrante. No se reescribe el historial existente.

## 4. Requisitos
- **RF-01 (Integridad de estados — H-02):** PostgreSQL rechaza `orders.status` fuera de `{PENDING, CONFIRMED}` y `users.role` fuera de `{ADMIN, CUSTOMER}`.
- **RF-02 (Concurrencia al agregar ítems — H-08):** `AddOrderItemUseCase` opera dentro de `UnitOfWorkProtocol` y bloquea el pedido (`for_update=True`) antes de modificarlo.
- **RF-03 (Conflictos controlados — H-09):** Un conflicto de integridad al agregar ítems se traduce a una excepción de dominio y responde `409`.
- **RF-04 (Configuración segura — H-12):** Con `APP_ENV=production`, la aplicación no arranca si `JWT_SECRET_KEY` es el valor de ejemplo o mide menos de 32 bytes.
- **RF-05 (ADMIN inicial consistente — H-13):** Si el correo configurado existe con otro perfil, el arranque falla con un error explícito.
- **RNF-01 (Contenerización — H-04, H-05, H-06):** La imagen excluye `.git`, `.env` y artefactos locales; los puertos del host son configurables; las dependencias están fijadas.
- **RNF-02 (Trazabilidad de pruebas — H-07):** Existe al menos una prueba con nombre descriptivo por cada caso mínimo de la Sección 16, enlazada a su criterio de aceptación.
- **RNF-03 (Calidad de código — H-10, H-11):** Sin imports a mitad de archivo y sin reglas de negocio duplicadas fuera del dominio.
- **RNF-04 (Documentación y proceso — H-01, H-03, H-14):** `memory.md`, `README.md` y `docs/PROMPTS.md` son consistentes con el estado real; el historial muestra ciclos `test:` → `feat:/fix:` → `refactor:` de ambos integrantes.

## 5. Criterios de Aceptación
- **CA-01:** Insertar un pedido con `status='FOO'` o un usuario con `role='SUPERADMIN'` en PostgreSQL lanza `IntegrityError`; `alembic current` muestra `0004` como `head`.
- **CA-02:** Una prueba unitaria verifica que `AddOrderItemUseCase` obtiene el pedido con `for_update=True` y confirma la transacción vía UnitOfWork.
- **CA-03:** Un conflicto de integridad al agregar ítems responde `409` (no `500`).
- **CA-04:** `Settings` con `APP_ENV=production` y secreto débil lanza error de validación.
- **CA-05:** `EnsureInitialAdminUseCase` lanza error si el correo existe con perfil `CUSTOMER`.
- **CA-06:** `docker compose up -d --build` funciona en una máquina con el puerto `5432` ocupado, y `ls -a /app` en el contenedor no muestra `.git` ni `.env`.
- **CA-07:** Cada caso de la Sección 16 tiene una prueba dedicada y figura en la matriz de trazabilidad de su `spec.md`.
- **CA-08:** `docker compose exec -T api pytest -v` pasa al 100 % (0 skipped) tras todos los cambios.
- **CA-09:** `memory.md` y `README.md` reflejan el estado real; `docs/PROMPTS.md` registra los prompts de esta feature con su modo (`PLAN`/`BUILD`).

## 6. Fuera de Alcance
- Nuevas funcionalidades de negocio (CRUD completo, pagos, etc.) — Sección 27.
- Reescritura del historial Git existente.

## 7. Trazabilidad
| Requisito | Hallazgo | Referencia en el enunciado |
| :--- | :--- | :--- |
| RF-01 | H-02 | Sección 12 (Persistencia: estados) |
| RF-02, RF-03 | H-08, H-09 | Sección 10 (RN-04, RN-05), Sección 13 (tratamiento de errores) |
| RF-04, RF-05 | H-12, H-13 | Secciones 5.2, 11 y 21 (ausencia de secretos) |
| RNF-01 | H-04, H-05, H-06 | Secciones 21, 22 y 24 (demo en laptop propia) |
| RNF-02 | H-07 | Secciones 15 y 16 |
| RNF-03 | H-10, H-11 | Sección 14 (Arquitectura Hexagonal), Sección 16 (Refactor) |
| RNF-04 | H-01, H-03, H-14 | Secciones 17, 18, 19, 20 y 23 |

## 8. Cobertura de los Casos Mínimos de la Sección 16 (CA-07)
| Caso del enunciado | Spec · Criterio | Pruebas |
| :--- | :--- | :--- |
| Registro válido de un cliente | 02 · CA-01 | `tests/integration/api/test_auth_api.py::test_register_valid_customer_returns_201_with_customer_role` |
| Autenticación válida e inválida | 02 · CA-03 | `tests/integration/api/test_auth_api.py::test_token_with_valid_credentials_returns_jwt_with_sub_and_role`<br>`tests/integration/api/test_auth_api.py::test_token_with_wrong_password_returns_401`<br>`tests/integration/api/test_auth_api.py::test_token_with_unknown_email_returns_401` |
| Acceso permitido según perfil y rechazado por falta de permisos | 02 · CA-05, 03 · CA-01/CA-04 | `tests/integration/api/test_auth_api.py::test_admin_only_route_allows_admin`<br>`tests/integration/api/test_auth_api.py::test_admin_only_route_rejects_customer_with_403`<br>`tests/integration/api/test_products_api.py::test_customer_cannot_create_product`<br>`tests/integration/api/test_orders_api.py::test_admin_cannot_create_order` |
| Creación válida de productos | 03 · CA-01 | `tests/integration/api/test_products_api.py::test_admin_creates_product_returns_201` |
| Cantidades inválidas en pedidos | 04 · CA-02 | `tests/integration/api/test_orders_api.py::test_add_item_with_invalid_quantity_returns_400`<br>`tests/unit/application/test_orders_use_cases.py::test_add_item_rejects_non_positive_quantity` |
| Creación de pedidos | 04 · CA-01 | `tests/integration/api/test_orders_api.py::test_customer_creates_pending_order_with_zero_total`<br>`tests/unit/application/test_orders_use_cases.py::test_customer_creates_pending_order_with_uuid_and_zero_total` |
| Intento de confirmar un pedido vacío | 04 · CA-03 | `tests/integration/api/test_orders_api.py::test_confirm_empty_order_returns_400`<br>`tests/unit/application/test_orders_use_cases.py::test_confirm_empty_order_raises_empty_order_error` |
| Intento de confirmar un pedido sin stock suficiente | 04 · CA-04 | `tests/integration/api/test_orders_api.py::test_confirm_with_insufficient_stock_returns_409_and_keeps_all_stock`<br>`tests/unit/application/test_orders_use_cases.py::test_confirm_with_insufficient_stock_rolls_back_all_products` |
| Confirmación correcta y reducción correcta del inventario | 04 · CA-05 | `tests/integration/api/test_orders_api.py::test_confirm_valid_order_returns_confirmed_and_reduces_stock`<br>`tests/unit/application/test_orders_use_cases.py::test_confirm_valid_order_reduces_stock_of_each_product` |
| Intento de confirmar nuevamente un pedido ya confirmado | 04 · CA-05 | `tests/integration/api/test_orders_api.py::test_reconfirm_confirmed_order_returns_409_without_reducing_stock`<br>`tests/unit/application/test_orders_use_cases.py::test_reconfirm_confirmed_order_raises_and_keeps_stock` |
| Cálculo correcto del total | 04 · CA-02 | `tests/integration/api/test_orders_api.py::test_add_item_calculates_total_from_price_and_quantity`<br>`tests/unit/application/test_orders_use_cases.py::test_add_item_calculates_total_from_price_and_quantity` |
| Intento de consultar pedidos de otro cliente | 04 · CA-06 | `tests/integration/api/test_orders_api.py::test_customer_cannot_read_another_customers_order`<br>`tests/integration/api/test_orders_api.py::test_customer_lists_only_own_orders`<br>`tests/unit/application/test_orders_use_cases.py::test_customer_cannot_read_another_customers_order` |
