# API de Gestión de Pedidos y Stock

Backend REST para la gestión de catálogo de productos, control de disponibilidad de stock y registro/confirmación de pedidos de clientes, desarrollado para la asignatura **Desarrollo de APIs con Python** (Universidad Católica Andrés Bello — UCAB).

---

## 1. Propósito del Proyecto

Proveer una API REST robusta, trazable y verificada mediante pruebas automatizadas que permita:
- Administrar un catálogo de productos y su stock disponible (`ADMIN`).
- Consultar productos, crear pedidos, agregar ítems y confirmarlos con descuento atómico de inventario (`CUSTOMER`).
- Garantizar autenticación OAuth2 + JWT, autorización estricta por perfil (`ADMIN` vs `CUSTOMER`) y persistencia real en PostgreSQL.

## 2. Integrantes

- **Santiago Chirinos**
- **Alejandra Teixeira**

## 3. Requisitos

- **Docker** y **Docker Compose** (para ejecución completa de API + PostgreSQL).
- **Git**.
- *(Opcional para ejecución local sin Docker)* Python 3.12+ y entorno virtual `.venv`.

## 4. Variables de Entorno Requeridas

Toda la configuración sensible se gestiona mediante variables de entorno (plantilla en [`.env.example`](.env.example)). **Nunca se debe versionar el archivo `.env` real.**

| Variable | Descripción | Valor de ejemplo (`.env.example`) |
| :--- | :--- | :--- |
| `APP_NAME` | Nombre de la aplicación FastAPI | `API de Gestión de Pedidos y Stock` |
| `APP_ENV` | Entorno de ejecución | `development` |
| `POSTGRES_USER` | Usuario de PostgreSQL | `postgres` |
| `POSTGRES_PASSWORD` | Contraseña de PostgreSQL | `changeme_local_only` |
| `POSTGRES_DB` | Nombre de la base de datos | `orders_stock_db` |
| `DATABASE_URL` | Cadena de conexión SQLAlchemy/Psycopg | `postgresql+psycopg://postgres:changeme_local_only@db:5432/orders_stock_db` |
| `POSTGRES_HOST_PORT` | Puerto del host donde se publica PostgreSQL (el contenedor `api` usa la red interna `db:5432`) | `5433` |
| `API_HOST_PORT` | Puerto del host donde se publica la API | `8000` |
| `JWT_SECRET_KEY` | Clave secreta para firmar tokens JWT. Con `APP_ENV=production` la API no arranca si es el valor de ejemplo o mide menos de 32 bytes | `replace_with_a_secure_random_secret_key` |
| `JWT_ALGORITHM` | Algoritmo de firma JWT | `HS256` |
| `JWT_ACCESS_TOKEN_EXPIRE_MINUTES` | Minutos de expiración del token | `60` |
| `INITIAL_ADMIN_EMAIL` | Correo del `ADMIN` inicial | `admin@example.com` |
| `INITIAL_ADMIN_PASSWORD` | Contraseña del `ADMIN` inicial | `changeme_admin_password` |

## 5. Procedimiento de Ejecución

1. Crear el archivo `.env` local a partir de la plantilla:
   ```powershell
   Copy-Item .env.example .env
   ```
2. Construir y levantar los servicios (`api` y `db` PostgreSQL 16 con volumen persistente `postgres_data`):
   ```powershell
   docker compose up -d --build
   ```
   Al iniciar, el contenedor `api` ejecuta automáticamente `alembic upgrade head` y levanta `uvicorn` en el puerto `8000`.
   PostgreSQL se publica en el host por el puerto `5433` (configurable con `POSTGRES_HOST_PORT`) para no chocar con una instalación local de PostgreSQL en `5432`. Si el puerto `8000` está ocupado, cambiar `API_HOST_PORT`.
3. Verificar salud y documentación interactiva:
   - Salud: `http://localhost:8000/health` (`{"status": "ok"}`)
   - Swagger UI: `http://localhost:8000/docs`

## 6. Procedimiento del Usuario `ADMIN` Inicial

- Al arrancar la aplicación (`lifespan` en `app/main.py`), se ejecuta `EnsureInitialAdminUseCase`.
- Lee `INITIAL_ADMIN_EMAIL` e `INITIAL_ADMIN_PASSWORD` desde las variables de entorno.
- Si el usuario no existe en PostgreSQL, lo crea con perfil `ADMIN`, `UUID` y contraseña hasheada con **Argon2id**.
- Si ya existe, el proceso es **idempotente** y no crea duplicados en reinicios posteriores.
- Si el correo configurado pertenece a un usuario `CUSTOMER`, el arranque **falla con un error explícito** (en lugar de arrancar sin ningún `ADMIN`).

## 7. Procedimiento para Ejecutar las Pruebas

### Dentro del contenedor Docker (incluye PostgreSQL real y E2E)
```powershell
docker compose exec -T api pytest -v
```

### En entorno local (pruebas unitarias y de API en memoria)
```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m pytest -v
```
*(Nota: las pruebas de persistencia/E2E contra PostgreSQL real se saltan automáticamente en local si `db:5432` no es accesible y se ejecutan completas dentro de Docker).*

## 8. Arquitectura Adoptada

La solución implementa **Arquitectura Hexagonal (Puertos y Adaptadores)** con aislamiento estricto del núcleo de negocio (`app/domain/` y `app/application/`):

```mermaid
flowchart LR
    HTTP["FastAPI Routers & AuthN/AuthZ"] --> APP["Application (Use Cases & DTOs)"]
    APP --> DOM["Domain (Entities, Rules, Exceptions)"]
    APP --> PORTS["Ports (typing.Protocol)"]
    SQL["SQLModel Repos & UnitOfWork"] -. implements .-> PORTS
    SEC["Argon2id Hasher & PyJWT Service"] -. implements .-> PORTS
    SQL --> DB[("PostgreSQL 16")]
```

- `app/domain/`: Entidades puras (`User`, `Product`, `Order`, `OrderItem`), `Enums`, excepciones de dominio y puertos definidos con `typing.Protocol`. Cero dependencias de FastAPI, SQLModel, SQLAlchemy, PyJWT o argon2-cffi.
- `app/application/`: Casos de uso y DTOs desacoplados de HTTP y base de datos.
- `app/infrastructure/`: Adaptadores de entrada (FastAPI, esquemas Pydantic, dependencias OAuth2/JWT, manejadores de error) y adaptadores de salida (modelos `SQLModel` `table=True`, mappers, repositorios PostgreSQL, `SqlModelUnitOfWork`, `Argon2PasswordHasher`, `JwtTokenService`).

## 9. Principales Decisiones de Diseño

- **100 % UUID:** Claves primarias y foráneas `UUID` en `users`, `products`, `orders` y `order_items`.
- **Inversión de dependencias con `typing.Protocol`:** Todo acceso a persistencia, hashing, JWT y reloj pasa por `Protocol`; los casos de uso se prueban con *fakes* en memoria, sin FastAPI ni PostgreSQL.
- **Seguridad:** `Argon2id` (`argon2-cffi`) para contraseñas y `PyJWT` para tokens de acceso; `POST /auth/register` usa `ConfigDict(extra="forbid")` para bloquear autoasignación de `ADMIN`. En producción se exige un `JWT_SECRET_KEY` propio de al menos 32 bytes.
- **El perfil se lee de la base de datos, no del token:** el JWT identifica al usuario (`sub`), pero en cada petición el perfil se obtiene de PostgreSQL. Si un usuario cambiara de perfil, el cambio aplica de inmediato sin esperar a que expire el token.
- **Autorización en dos capas:** el router aplica `require_roles(...)` (rechazo temprano con `403`) y el caso de uso vuelve a validar perfil y propiedad del pedido. Así la regla se cumple aunque el caso de uso se invoque desde otro adaptador.
- **`403` (y no `404`) al acceder a un pedido ajeno (D-01):** el cliente está autenticado y el recurso existe, pero no tiene permiso; `403` comunica exactamente eso (RN-07). Ocultar la existencia con `404` sería más hermético, pero los ids son `UUID` aleatorios y no se pueden adivinar.
- **`400` para reglas de negocio, `422` para formato (D-03):** `422` lo genera FastAPI/Pydantic cuando el JSON no cumple el esquema (precio `0`, stock negativo, campo extra `role`); `400` indica que el request es válido pero viola una regla (cantidad `≤ 0`, pedido vacío). Los conflictos con el estado actual (stock insuficiente, pedido ya confirmado, correo duplicado) responden `409`.
- **El stock se valida al confirmar, no al agregar:** agregar ítems no reserva inventario; la verificación (RN-03) y el descuento (RN-04) ocurren juntos y de forma atómica en la confirmación, que es cuando el stock realmente se compromete.
- **Precio unitario capturado al agregar:** cada ítem guarda `unit_price` con el precio vigente del producto al agregarlo (si se agrega otra vez el mismo producto, se suman las cantidades en un solo ítem). El total (RN-06) es la suma de `unit_price × cantidad`, calculada con `Decimal`.
- **Precisión monetaria:** Uso de `Decimal` (2 decimales) en dominio, aplicación, esquemas y `Numeric(12, 2)` en PostgreSQL.
- **Atomicidad y concurrencia:** `ConfirmOrderUseCase` utiliza `UnitOfWorkProtocol` (`SqlModelUnitOfWork`) con bloqueo `SELECT ... FOR UPDATE` en orden determinístico de `product_id` y rollback automático si algún producto carece de stock suficiente. `AddOrderItemUseCase` también bloquea el pedido, por lo que no se puede agregar un ítem mientras el pedido se confirma, y dos agregados simultáneos al mismo pedido se atienden uno después del otro (si es el mismo producto, se suman las cantidades). Como red de seguridad, si un `INSERT` duplicado del mismo producto llegara a la base de datos sin pasar por ese bloqueo, la restricción única se traduce a `409` en lugar de `500`.
- **Estados y perfiles válidos en la base de datos (D-02):** restricciones `CHECK` (`ck_orders_status_valid`, `ck_users_role_valid`) además de los `Enum` del dominio. Se prefirió `CHECK` a un `ENUM` nativo de PostgreSQL (más difícil de migrar) o a una tabla de catálogo (innecesaria para dos valores fijos).
- **Metodología SDD + TDD:** Documentación por feature en `specs/<feature>/{spec.md, plan.md, tasks.md}`, pruebas `RED -> GREEN -> REFACTOR` (visibles en el historial como commits `test:` seguidos de `feat:`/`fix:` y `refactor:`), registro de prompts en [`docs/PROMPTS.md`](docs/PROMPTS.md) y estado del proyecto en [`memory.md`](memory.md).

## 10. Forma de Autenticarse

1. Obtener un token JWT enviando credenciales como formulario (`application/x-www-form-urlencoded`) a `POST /auth/token` (`username` = email):
   ```powershell
   curl.exe -X POST http://localhost:8000/auth/token -d "username=admin@example.com&password=changeme_admin_password"
   ```
2. Enviar el token recibido en el header `Authorization: Bearer <access_token>` en las rutas protegidas (o usar el botón **Authorize** en `http://localhost:8000/docs`).

## 11. Forma de Utilizar los Perfiles Disponibles (`ADMIN` y `CUSTOMER`)

| Operación | `ADMIN` | `CUSTOMER` | Reglas de Negocio |
| :--- | :---: | :---: | :--- |
| `POST /auth/register` | Público | Público (crea `CUSTOMER`) | Bloquea `role: ADMIN` (`422`) |
| `POST /auth/token` | Sí | Sí | OAuth2 + JWT (`401` si inválido) |
| `GET /auth/me` | Sí | Sí | Identidad autenticada |
| `POST /products` | Sí | `403` | RN-08 |
| `GET /products`, `GET /products/{id}` | Sí | Sí | Catálogo autenticado |
| `GET /products/{id}/stock`, `PATCH /products/{id}/stock` | Sí | `403` | RN-08, gestión de stock |
| `POST /orders` | `403` | Sí | Crea pedido `PENDING` |
| `POST /orders/{id}/items` | `403` | Sí (propios) | RN-01, RN-05, RN-06, RN-07 |
| `POST /orders/{id}/confirm` | `403` | Sí (propios) | RN-02, RN-03, RN-04, RN-05, RN-07 |
| `GET /orders` | Todos | Solo propios | RN-07 |
| `GET /orders/{id}` | Cualquiera | Solo propios (`403` ajenos) | RN-07 |

## 12. Códigos de Respuesta HTTP

| Código | Significado | Ejemplos |
| :---: | :--- | :--- |
| `200` | Operación correcta | Login, consultas, agregar ítem, confirmar pedido, actualizar stock |
| `201` | Recurso creado | `POST /auth/register`, `POST /products`, `POST /orders` |
| `400` | Request válido que viola una regla de negocio | Cantidad `≤ 0` (RN-01), confirmar pedido vacío (RN-02) |
| `401` | No autenticado | Sin token, token inválido o expirado, credenciales incorrectas |
| `403` | Autenticado pero sin permiso | `CUSTOMER` crea productos (RN-08), `ADMIN` crea pedidos, pedido de otro cliente (RN-07) |
| `404` | Recurso inexistente | Producto o pedido con `UUID` desconocido |
| `409` | Conflicto con el estado actual | Stock insuficiente (RN-03), pedido ya confirmado (RN-05), correo ya registrado, `INSERT` duplicado del mismo producto en un pedido (red de seguridad) |
| `422` | Formato o validación del request | Precio `≤ 0`, stock negativo, `role` en el registro, contraseña corta, `UUID` mal formado |

## 13. Guion de Demostración (Sección 24)

Con la API levantada (`docker compose up -d --build`), el script [`docs/demo.ps1`](docs/demo.ps1) recorre la demostración completa e indica en verde/rojo si cada paso devuelve el código esperado:

```powershell
powershell -ExecutionPolicy Bypass -File docs/demo.ps1
```

| Paso | Qué se muestra | Resultado esperado |
| :--- | :--- | :--- |
| 1. Registro y autenticación | Registro de `CUSTOMER`; intento con `role: ADMIN`; login incorrecto y correcto; login del `ADMIN` inicial | `201`, `422`, `401`, `200` |
| 2. Perfiles | `CUSTOMER` intenta crear producto o consultar stock; `ADMIN` intenta crear pedido | `403` |
| 3. Productos | `ADMIN` crea Teclado (`25.50`, stock 5) y Mouse (`10.00`, stock 2); precio `0` rechazado; `CUSTOMER` lista el catálogo | `201`, `422`, `200` |
| 4. Pedido | Confirmar vacío; cantidad `0`; agregar 2 Teclados + 3 Mouse (total `81.00`); confirmar sin stock suficiente; reponer stock; confirmar; re-confirmar | `400`, `400`, `200`, `409`, `200`, `409` |
| 5. Stock y propiedad | Teclado `5 → 3`, Mouse `5 → 2`; otro cliente no ve el pedido; `ADMIN` sí | `200`, `403`, `200` |
| 6. Persistencia | `docker compose down` → `docker compose up -d`; el pedido sigue `CONFIRMED` y el stock descontado | `200` |
| 7. Pruebas | `docker compose exec -T api pytest -v` | Todas en verde, 0 omitidas |

Para mostrarlo paso a paso, los mismos requests pueden ejecutarse desde Swagger UI (`http://localhost:8000/docs`, botón **Authorize**).
