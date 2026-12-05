---
name: test
description: Ejecutar la suite de tests y registrar el resultado en el plan.
---
# /test

Ejecuta `pytest` con el entorno del proyecto. Si hay tests de UI, usa `DISPLAY` o Xvfb.

Reporta pasados, fallidos y saltados, y actualiza el paso correspondiente de `.nano/agent_task.md`.
