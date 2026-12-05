# API de Gestión de Pedidos y Stock

Este documento define las reglas, arquitectura, estándares y flujo de trabajo obligatorios para el desarrollo del proyecto final **API de Gestión de Pedidos y Stock** (UCAB — Desarrollo de APIs con Python). Todo código, diseño y documentación generada debe adherirse estrictamente a estas directrices.

## 1. Descripción y Alcance del Proyecto

Backend de un sistema de gestión de catálogo de productos, control de disponibilidad de stock y registro de pedidos de clientes.

* **Alcance:** Exclusivamente API REST (sin frontend, app móvil, pasarelas de pago, envíos, recuperación de contraseñas ni verificación de correo).
* **Prioridades:** Correctitud, organización, trazabilidad, pruebas automatizadas, claridad y coherencia arquitectónica.

### Stack Tecnológico Obligatorio

* **Lenguaje / Framework:** Python + FastAPI (como adaptador de entrada HTTP).
* **Base de Datos y Persistencia:** PostgreSQL (persistencia real con volúmenes en Docker), **SQLModel** (como ORM en la capa de infraestructura) y **Alembic** (para gestión de migraciones de esquema).
* **Seguridad:** OAuth2 + JWT. Contraseñas hasheadas de forma segura (nunca en texto plano).
* **Contenedores:** Docker y Docker Compose (servicios mínimos: `api` y `db`/PostgreSQL).
* **Pruebas:** Pytest (siguiendo TDD).
* **Control de Versiones:** Git y GitHub con commits semánticos.

## 2. Arquitectura Hexagonal y Principio de Inversión de Dependencias

La solución debe implementarse bajo **Arquitectura Hexagonal (Puertos y Adaptadores)**, manteniendo el núcleo de negocio completamente aislado de FastAPI, SQLModel y PostgreSQL.

### Regla de Oro: Inversión de Dependencias e Interfaces (Prioridad Máxima)

* **Todo acceso a servicios de la capa de infraestructura DEBE pasar por una interfaz/puerto definida con `typing.Protocol`.**
* Las capas de **Dominio** y **Aplicación (Casos de Uso)** nunca deben importar ni depender directamente de implementaciones concretas de infraestructura (SQLModel, SQLAlchemy, Alembic, Passlib/Bcrypt, PyJWT, FastAPI, etc.).
* **Aislamiento de SQLModel:** Las clases con `table=True` de SQLModel son **modelos de persistencia de infraestructura**, no entidades puras de dominio. El dominio debe usar clases puras de Python (`dataclasses` o clases estándar) y los adaptadores de repositorio deben mapear entre los modelos SQLModel y las entidades de dominio.
* Para cualquier servicio externo o de infraestructura (repositorios de persistencia, hashing de contraseñas, generación/verificación de tokens JWT, proveedor de reloj/fechas, etc.), se debe:
  1. Definir primero el **Puerto (Interfaz)** en la capa de dominio o aplicación utilizando estrictamente `typing.Protocol`.
  2. Inyectar dicha interfaz en los casos de uso mediante inyección de dependencias.
  3. Implementar el **Adaptador** concreto en la capa de infraestructura cumpliendo con el contrato del `Protocol`.
* Esto garantiza que los casos de uso y las reglas de negocio sean 100% testeables de forma unitaria con *fakes/mocks* en memoria, sin levantar PostgreSQL ni FastAPI.

### Separación de Capas

* **Dominio (`domain/`):** Entidades puras, Value Objects, Excepciones de dominio, Reglas de negocio puras y Puertos de salida (`typing.Protocol`). Cero dependencias de frameworks u ORMs.
* **Aplicación (`application/`):** Casos de uso, DTOs de entrada/salida de aplicación y Puertos de entrada/salida (`typing.Protocol`).
* **Infraestructura (`infrastructure/`):**
  * *Adaptadores de entrada:* Rutas FastAPI, esquemas Pydantic de request/response, dependencias de autenticación/autorización, manejo global de errores HTTP.
  * *Adaptadores de salida:* Modelos de tabla SQLModel, repositorios PostgreSQL, migraciones de Alembic, servicio de hashing, servicio JWT, inicializador del usuario ADMIN.
  * *Configuración:* Lectura de variables de entorno, engine/sesiones de BD, composición de dependencias (wiring).

## 3. Requisitos Funcionales y Reglas de Negocio

### Identificadores

* **UUID obligatorio** como clave primaria (y foránea en relaciones) para: `Usuario`, `Producto`, `Pedido` y `Elemento de Pedido`.
* **Prohibido** utilizar IDs numéricos autoincrementales para estas entidades.

### Usuarios, Perfiles y Autenticación

* Perfiles exclusivos: `ADMIN` y `CUSTOMER`.
* **Registro público (`POST /auth/register`):** Solo crea usuarios `CUSTOMER`. Nunca debe permitir asignar el perfil `ADMIN`.
* **Autenticación (`POST /auth/token`):** OAuth2 + JWT. El token debe identificar al usuario y su perfil. Diferenciar claramente entre **autenticación** (quién es) y **autorización** (qué puede hacer).
* **Administrador inicial:** Al iniciar la aplicación, verificar si existe el `ADMIN` inicial usando variables de entorno. Si no existe, crearlo con contraseña hasheada. Si ya existe, no duplicarlo.

### Entidades y Operaciones Mínimas

* **Productos:** `id (UUID)`, `nombre`, `descripción (opcional)`, `precio`, `cantidad_disponible (stock)`.
  * `POST /products` (solo `ADMIN`).
  * `GET /products` y `GET /products/{id}` (usuarios autenticados).
  * Consulta de disponibilidad de stock (`ADMIN`).
* **Pedidos:** `id (UUID)`, `cliente (UUID)`, `fecha_creación`, `estado`, `items (productos y cantidades)`, `total`.
  * `POST /orders` (`CUSTOMER`: crear pedido).
  * `POST /orders/{id}/items` (`CUSTOMER`: agregar productos a su pedido).
  * `POST /orders/{id}/confirm` (`CUSTOMER`: confirmar su pedido).
  * `GET /orders/{id}` (`CUSTOMER`: solo propios; `ADMIN`: cualquier pedido).
  * Consulta de listado de pedidos (`CUSTOMER`: solo propios; `ADMIN`: todos los registrados).

### Reglas de Negocio Obligatorias (RN)

* **RN-01 (Cantidad válida):** No se puede agregar a un pedido una cantidad $\le 0$.
* **RN-02 (Pedido con productos):** Un pedido debe tener al menos un producto para poder confirmarse.
* **RN-03 (Disponibilidad de stock):** No se puede confirmar un pedido si algún producto no tiene stock suficiente.
* **RN-04 (Actualización de inventario):** Al confirmar correctamente un pedido, se descuenta del stock la cantidad de cada producto.
* **RN-05 (Confirmación única):** Un pedido ya confirmado no puede volver a confirmarse.
* **RN-06 (Cálculo del total):** El total del pedido deberá calcularse a partir del precio de los productos y las cantidades solicitadas.
* **RN-07 (Propiedad del pedido):** Un `CUSTOMER` solo puede consultar y modificar sus propios pedidos.
* **RN-08 (Autorización administrativa):** La creación/administración de productos está restringida exclusivamente al perfil `ADMIN`.

## 4. Metodología de Trabajo Obligatoria

### A. Specification-Driven Development (SDD) por Feature

**No se debe escribir código de implementación sin antes pasar por el flujo SDD.**
Cada funcionalidad (feature) debe tener su propia carpeta dentro de `specs/` con la estructura obligatoria de tres documentos:

```
specs/
└── <nombre-de-la-feature>/
    ├── spec.md    # Necesidad, requisitos, reglas de negocio aplicables y criterios de aceptación.
    ├── plan.md    # Diseño técnico, puertos/interfaces (Protocol), modelos SQLModel/migraciones y adaptadores.
    └── tasks.md   # Lista atómica y ordenada de tareas (pruebas, implementación, migración, verificación).
```

El flujo por cada feature debe ser estrictamente:
`Necesidad` $\rightarrow$ `spec.md` $\rightarrow$ `plan.md` $\rightarrow$ `tasks.md` $\rightarrow$ `Pruebas (RED)` $\rightarrow$ `Implementación (GREEN)` $\rightarrow$ `Refactor` $\rightarrow$ `Verificación`.

### B. Test-Driven Development (TDD)

Toda funcionalidad principal y regla de negocio debe desarrollarse siguiendo el ciclo:

1. **RED:** Escribir la prueba que falle describiendo el comportamiento esperado.
2. **GREEN:** Escribir la implementación mínima necesaria para pasar la prueba.
3. **REFACTOR:** Mejorar el diseño manteniendo las pruebas en verde.

Casos mínimos obligatorios a cubrir en `tests/`:

* Registro válido de cliente y bloqueo de autoasignación de `ADMIN`.
* Autenticación válida e inválida.
* Acceso permitido y rechazado por perfil (`ADMIN` vs `CUSTOMER`).
* Creación válida de productos.
* Cantidades inválidas ($\le 0$).
* Creación de pedidos y cálculo correcto del total.
* Intento de confirmar un pedido vacío.
* Intento de confirmar un pedido sin stock suficiente.
* Confirmación exitosa y reducción correcta del inventario.
* Intento de re-confirmar un pedido ya confirmado.
* Intento de consultar o modificar pedidos de otro cliente.

## 5. Control del Agente, Trazabilidad y Repositorio

### Comportamiento Esperado del Agente

* **Trabajo incremental:** Nunca generar el proyecto completo de una sola vez. Trabajar una feature y una tarea a la vez.
* **Revisión previa:** Antes de aplicar cambios significativos de arquitectura, diseño, migraciones o contratos de API, presentar el plan y esperar aprobación explícita.
* **Memoria del proyecto (`memory.md`):** Mantener actualizado `memory.md` al finalizar cada hito con: estado actual, decisiones tomadas, features completadas, pendientes, última verificación y próximo paso. (No convertirlo en un log de chat).
* **Registro de prompts (`docs/PROMPTS.md`):** Recordar o ayudar al equipo a documentar los prompts relevantes (especificaciones, planes, decisiones arquitectónicas, pruebas y refactorizaciones), indicando el modo utilizado (`PLAN` / `BUILD`) cuando aplique.

### Estructura Mínima del Repositorio

```
.
├── README.md
├── AGENTS.md / GEMINI.md
├── memory.md
├── Dockerfile
├── docker-compose.yml
├── alembic.ini
├── alembic/
├── requirements.txt
├── .env.example
├── app/
├── tests/
├── specs/
└── docs/
    └── PROMPTS.md
```

### Git y Seguridad

* Utilizar **Conventional Commits** claros y atómicos (ej. `docs: define product specification`, `test: define product creation behavior`, `feat: implement product creation`, `refactor: introduce persistence adapter`).
* **Seguridad:** Jamás incluir archivos `.env` reales, contraseñas, tokens o claves privadas en el repositorio. Toda configuración sensible debe declararse como plantilla en `.env.example`.