---
name: status
description: Marcar el estado de una tarea del plan visible del agente.
---
# /status

Uso: `/status <id> <pending|in_progress|completed>`.

Actualiza `.nano/agent_task.md`, vuelve a abrirlo si está cerrado y estructura los estados como `[ ]`, `[-]` o `[x]`.
