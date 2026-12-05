---
name: workflow-enforcer
description: Obliga a seguir el flujo SDD y a mantener actualizado el checklist de tareas tras cada acción.
auto: true
---
# Workflow Enforcer

- Verificar estado, dependencias y permisos antes de ejecutar una acción.
- Crear o actualizar `.nano/agent_task.md` al iniciar una tarea de varias partes.
- Marcar cada paso como `[ ]` pendiente, `[-]` en progreso o `[x]` completado inmediatamente después de la acción.
- Abrir ese archivo en el editor si el entorno lo permite.
- Nunca saltarse pasos ni dar por terminado un trabajo con tareas pendientes.
- Al finalizar, informar qué pasos quedaron completados y cuáles no.
