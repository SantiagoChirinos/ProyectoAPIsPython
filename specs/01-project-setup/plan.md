# Plan Técnico — Feature 1: `01-project-setup`

## 1. Estructura de Directorios a Crear
```text
.
├── .gitignore
├── .env.example
├── requirements.txt
├── pytest.ini
├── Dockerfile
├── docker-compose.yml
├── alembic.ini
├── alembic/
│   ├── env.py
│   ├── script.py.mako
│   └── versions/
│       └── .gitkeep
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── domain/
│   │   ├── __init__.py
│   │   ├── entities/__init__.py
│   │   └── ports/__init__.py
│   ├── application/
│   │   ├── __init__.py
│   │   ├── dtos/__init__.py
│   │   └── use_cases/__init__.py
│   └── infrastructure/
│       ├── __init__.py
│       ├── config/
│       │   ├── __init__.py
│       │   ├── settings.py
│       │   └── database.py
│       ├── security/__init__.py
│       ├── persistence/__init__.py
│       └── http/
│           ├── __init__.py
│           └── routers/
│               ├── __init__.py
│               └── health.py
└── tests/
    ├── __init__.py
    ├── conftest.py
    ├── fakes/__init__.py
    ├── unit/
    │   ├── __init__.py
    │   ├── test_settings.py
    │   └── test_hexagonal_boundaries.py
    └── integration/
        ├── __init__.py
        └── test_health.py
```

## 2. Configuración y Variables de Entorno
- **`app/infrastructure/config/settings.py`:** Clase `Settings(BaseSettings)` usando `pydantic_settings.SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")` con función cacheada `get_settings()`.
- **Variables declaradas en `.env.example` (con valores placeholder seguros):**
  - `APP_NAME=API de Gestión de Pedidos y Stock`
  - `APP_ENV=development`
  - `POSTGRES_USER=postgres`
  - `POSTGRES_PASSWORD=changeme_local_only`
  - `POSTGRES_DB=orders_stock_db`
  - `DATABASE_URL=postgresql+psycopg://postgres:changeme_local_only@db:5432/orders_stock_db`
  - `JWT_SECRET_KEY=replace_with_a_secure_random_secret_key`
  - `JWT_ALGORITHM=HS256`
  - `JWT_ACCESS_TOKEN_EXPIRE_MINUTES=60`
  - `INITIAL_ADMIN_EMAIL=admin@example.com`
  - `INITIAL_ADMIN_PASSWORD=changeme_admin_password`

## 3. Base de Datos y Alembic
- **`app/infrastructure/config/database.py`:** Crea el `engine` con `create_engine(settings.database_url, echo=False)` y expone el generador `get_session()` con `Session(engine)`.
- **`alembic.ini` y `alembic/env.py`:** `env.py` importa `get_settings()` para fijar `sqlalchemy.url` dinámicamente y asigna `target_metadata = SQLModel.metadata` para soportar `alembic revision --autogenerate` en Features 02–04.

## 4. Adaptador HTTP Inicial
- **`app/infrastructure/http/routers/health.py`:** Router con prefijo vacío y tag `"health"`, endpoint `GET /health` retornando `{"status": "ok"}`.
- **`app/main.py`:** Función `create_app() -> FastAPI` que instancia `FastAPI(title=settings.app_name)` e incluye `health_router`, exponiendo `app = create_app()`.

## 5. Dependencias (`requirements.txt`)
- Framework y servidor: `fastapi`, `uvicorn[standard]`, `python-multipart`
- Persistencia y migraciones: `sqlmodel`, `psycopg[binary]`, `alembic`
- Configuración: `pydantic-settings`
- Seguridad (aislada tras `Protocol` en Feature 2): `PyJWT`, `argon2-cffi`
- Pruebas: `pytest`, `httpx`

## 6. Contenerización (`Dockerfile` y `docker-compose.yml`)
- **`Dockerfile`:** Basado en `python:3.12-slim`, `WORKDIR /app`, copia e instala `requirements.txt`, copia el proyecto y ejecuta `uvicorn app.main:app --host 0.0.0.0 --port 8000`.
- **`docker-compose.yml`:**
  - `db`: imagen `postgres:16-alpine`, `env_file: .env`, volumen `postgres_data:/var/lib/postgresql/data`, `healthcheck` con `pg_isready -U ${POSTGRES_USER} -d ${POSTGRES_DB}`.
  - `api`: `build: .`, puerto `8000:8000`, `env_file: .env`, `depends_on` `db` con `condition: service_healthy`.

## 7. Estrategia de Pruebas (TDD)
1. **RED:** Escribir `tests/unit/test_settings.py`, `tests/unit/test_hexagonal_boundaries.py` (verifica vía AST que `app/domain` y `app/application` no importan frameworks) y `tests/integration/test_health.py` (`GET /health` → `200`, `{"status": "ok"}`).
2. **GREEN:** Implementar `settings.py`, `database.py`, `health.py` y `main.py` hasta pasar todos los tests.
3. **REFACTOR:** Limpiar duplicaciones y validar ejecución en local y Docker.
