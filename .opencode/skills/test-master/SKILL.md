---
name: test-master
description: Pruebas unitarias, integración, cobertura y verificación antes de cerrar una tarea.
auto: false
---
# Test Master

- Todo módulo nuevo requiere pruebas `pytest` en `tests/test_<modulo>.py`.
- Usar datos de prueba table-driven cuando varios casos compartan estructura.
- Para UI, saltar si no hay `DISPLAY` y ejecutar con Xvfb cuando sea posible.
- Verificar lint y typecheck si el proyecto los define.
- No dar una tarea por completada sin ejecutar la suite o explicar por qué no se pudo.
