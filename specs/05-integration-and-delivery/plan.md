# Plan Técnico — Feature 5: `05-integration-and-delivery`

## 1. Prueba E2E HTTP sobre PostgreSQL Real
- **`tests/integration/api/test_e2e_postgres.py`:**
  - Usa `with TestClient(create_app(init_admin_on_startup=True)) as client:` sin `dependency_overrides`.
  - Ejecuta el flujo completo de `ADMIN`, `CUSTOMER` A y `CUSTOMER` B validando RN-01..RN-08, rollback atómico y descuento de stock en PostgreSQL real.
  - Limpia todos los registros temporales creados en `finally:`.

## 2. Verificación de Persistencia Docker (`down` → `up -d`)
1. Crear producto, registrar cliente y confirmar pedido vía HTTP.
2. Ejecutar `docker compose down` (sin `-v`) y luego `docker compose up -d`.
3. Verificar vía HTTP que el producto mantiene su stock descontado, el pedido sigue `CONFIRMED` y el `ADMIN` inicial no se duplicó.
4. Limpiar registros temporales de prueba.

## 3. Documentación `README.md` y Auditoría
- Redactar `README.md` con los 11 apartados obligatorios de la Sección 23.
- Verificar `pytest -v` local y en Docker, `git status -s`, `memory.md` y `docs/PROMPTS.md`.
