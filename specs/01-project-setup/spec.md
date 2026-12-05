# Especificación — Feature 1: `01-project-setup`

## 1. Necesidad
Establecer la base estructural del proyecto **API de Gestión de Pedidos y Stock**, incluyendo el esqueleto de Arquitectura Hexagonal, contenerización con Docker y Docker Compose (API + PostgreSQL con volumen persistente), gestión de configuración por variables de entorno, configuración inicial de Alembic para migraciones, entorno de pruebas con Pytest y un endpoint de salud (`GET /health`) para verificar el arranque del servicio.

## 2. Alcance
### Incluye
- Esqueleto de paquetes Python bajo Arquitectura Hexagonal (`app/domain`, `app/application`, `app/infrastructure`) y estructura de pruebas (`tests/unit`, `tests/integration`, `tests/fakes`).
- Archivos base del repositorio: `.gitignore`, `.env.example`, `requirements.txt`, `pytest.ini`.
- Contenerización: `Dockerfile` para la API y `docker-compose.yml` con servicios `api` y `db` (PostgreSQL 16 con volumen persistente y `healthcheck`).
- Configuración tipada desde variables de entorno (`Settings`) y fábrica de aplicación FastAPI (`create_app()`) con `GET /health`.
- Configuración de Alembic (`alembic.ini` y `alembic/env.py`) conectada a `SQLModel.metadata` y `DATABASE_URL`.

### Fuera de alcance (Features posteriores)
- Entidades, puertos, casos de uso, modelos SQLModel y endpoints de Usuarios/Auth (`02-auth-and-users`), Productos/Stock (`03-products-and-stock`) y Pedidos (`04-orders-and-confirmation`).
- Reglas de negocio RN-01 a RN-08.

## 3. Requisitos Funcionales y No Funcionales

### Requisitos Funcionales (RF)
- **RF-01 (Endpoint de salud):** La API debe exponer `GET /health` retornando código `200 OK` y cuerpo `{"status": "ok"}`.
- **RF-02 (Configuración por entorno):** La aplicación debe leer su configuración (base de datos, JWT, administrador inicial) desde variables de entorno sin valores secretos quemados en el código.
- **RF-03 (Contenedores y persistencia):** `docker-compose.yml` debe orquestar los servicios `api` y `db` (PostgreSQL 16) utilizando un volumen nombrado (`postgres_data`) para persistir los datos tras reinicios.
- **RF-04 (Migraciones):** Alembic debe estar configurado para leer `DATABASE_URL` dinámicamente y detectar metadatos de `SQLModel.metadata`.
- **RF-05 (Entorno de pruebas):** `pytest` debe poder ejecutarse de forma local y dentro del contenedor `api`.

### Requisitos No Funcionales (RNF)
- **RNF-01 (Aislamiento Hexagonal):** Los paquetes `app/domain/` y `app/application/` no deben importar `fastapi`, `sqlmodel`, `sqlalchemy`, `alembic`, `jwt` ni `argon2`.
- **RNF-02 (Seguridad en repositorio):** `.gitignore` debe excluir `.env`, `__pycache__/`, `.pytest_cache/`, entornos virtuales y archivos temporales. Jamás se deben versionar credenciales reales.
- **RNF-03 (Trazabilidad SDD/TDD):** El desarrollo de esta feature sigue `spec.md` → `plan.md` → `tasks.md` → `RED` → `GREEN` → `REFACTOR`.

## 4. Criterios de Aceptación
- **CA-01:** Al ejecutar `pytest`, todas las pruebas iniciales (configuración, `GET /health` y verificación de aislamiento hexagonal) pasan en verde.
- **CA-02:** Al ejecutar `docker compose up -d --build`, el servicio `db` alcanza estado `healthy` y `api` responde `200 OK` en `GET /health`.
- **CA-03:** `alembic current` se ejecuta sin errores contra la base de datos PostgreSQL del contenedor.
- **CA-04:** `git status` no muestra archivos `.env` ni secretos expuestos.

## 5. Trazabilidad
| Requisito | Referencia en `proyecto_final.pdf` |
| :--- | :--- |
| RF-01, RNF-01 | Secciones 13 (FastAPI) y 14 (Arquitectura Hexagonal) |
| RF-02, RNF-02 | Secciones 5.2, 21 y 23 (Seguridad y variables de entorno) |
| RF-03 | Secciones 12 (Persistencia) y 22 (Contenerización) |
| RF-04 | Sección 12 y stack obligatorio (`AGENTS.md`) |
| RF-05, RNF-03 | Secciones 15 (SDD), 16 (TDD) y 20 (Git) |
