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
| `JWT_SECRET_KEY` | Clave secreta para firmar tokens JWT | `replace_with_a_secure_random_secret_key` |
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
- **Inversión de dependencias con `typing.Protocol`:** Todo acceso a persistencia, hashing, JWT y reloj pasa por `Protocol`.
- **Seguridad:** `Argon2id` (`argon2-cffi`) para contraseñas y `PyJWT` para tokens de acceso; `POST /auth/register` usa `ConfigDict(extra="forbid")` para bloquear autoasignación de `ADMIN`.
- **Precisión monetaria:** Uso de `Decimal` (2 decimales) en dominio, aplicación, esquemas y `Numeric(12, 2)` en PostgreSQL.
- **Atomicidad y concurrencia:** `ConfirmOrderUseCase` utiliza `UnitOfWorkProtocol` (`SqlModelUnitOfWork`) con bloqueo `SELECT ... FOR UPDATE` en orden determinístico de `product_id` y rollback automático si algún producto carece de stock suficiente.
- **Metodología SDD + TDD:** Documentación por feature en `specs/<feature>/{spec.md, plan.md, tasks.md}`, pruebas `RED -> GREEN -> REFACTOR` y registro de prompts en [`docs/PROMPTS.md`](docs/PROMPTS.md).

## 10. Forma de Autenticarse

1. Obtener un token JWT enviando credenciales como formulario (`application/x-www-form-urlencoded`) a `POST /auth/token` (`username` = email):
   ```powershell
   curl -X POST http://localhost:8000/auth/token -d "username=admin@example.com&password=changeme_admin_password"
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
