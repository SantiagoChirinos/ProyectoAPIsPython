# Especificación — Feature 5: `05-integration-and-delivery`

## 1. Necesidad
Validar la integración completa del sistema sobre PostgreSQL real sin fakes, comprobar la persistencia real de datos tras detener y reiniciar los contenedores Docker (`docker compose down` → `docker compose up -d`), documentar el repositorio en `README.md` con todos los apartados exigidos en la Sección 23 de `proyecto_final.pdf`, y realizar la auditoría final previa a la entrega.

## 2. Alcance
### Incluye
- Prueba E2E HTTP completa contra PostgreSQL real (`tests/integration/api/test_e2e_postgres.py`) sin `dependency_overrides`.
- Verificación de persistencia real en volumen Docker `postgres_data` tras `docker compose down` y `docker compose up -d`.
- Documentación completa en `README.md` cubriendo los 11 puntos obligatorios de la Sección 23.
- Auditoría de seguridad (ausencia de `.env` y secretos), estructura mínima del repositorio y cierre de `memory.md` y `docs/PROMPTS.md`.

## 3. Requisitos Funcionales y No Funcionales
- **RF-01 (Prueba E2E real):** Ejecutar el flujo completo (ADMIN inicial, creación de productos, registro de clientes, bloqueo de `ADMIN`, creación/edición/confirmación de pedidos, RN-01..RN-08) contra PostgreSQL real.
- **RF-02 (Persistencia real):** Tras `docker compose down` y `docker compose up -d`, los productos, stock descontado, usuarios y pedidos confirmados deben mantenerse intactos y el `ADMIN` inicial no debe duplicarse.
- **RF-03 (Documentación `README.md`):** Incluir propósito, integrantes, requisitos, ejecución, pruebas, variables de entorno, arquitectura, decisiones de diseño, autenticación, uso de perfiles y procedimiento del `ADMIN` inicial.
- **RF-04 (Auditoría pre-entrega):** Verificar ausencia de secretos en `git status` y cobertura de los 14 casos mínimos de TDD (Sección 16).

## 4. Criterios de Aceptación
- **CA-01:** `docker compose exec -T api pytest -v` pasa al 100 % incluyendo `test_e2e_postgres.py` (0 skipped, 0 failed).
- **CA-02:** Los datos persisten intactos tras `docker compose down` seguido de `docker compose up -d`.
- **CA-03:** `README.md` contiene los 11 apartados obligatorios de la Sección 23.
- **CA-04:** `git status -s` no muestra archivos `.env`, `.venv` ni secretos.

## 5. Trazabilidad
| Requisito | Referencia en `proyecto_final.pdf` |
| :--- | :--- |
| RF-01, RF-02 | Secciones 12, 16, 22 y 24 |
| RF-03, RF-04 | Secciones 21 y 23 |
