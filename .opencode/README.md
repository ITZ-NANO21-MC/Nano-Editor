# Bundle SDD del agente

Este directorio contiene la metodología por defecto que NanoEditor ofrece al agente:

- `skills/`: 9 guías de trabajo (SDD, flujo, dependencias, riesgo, plantillas, tests, revisión y auditoría).
- `commands/`: 9 plantillas invocables (`/plan`, `/status`, `/test`, `/review`, `/verify`, `/deliver`, `/flujo`, `/manual`, `/ahorro`).
- `agents/`: `sdd-agent` (perfil por defecto) y `delivery-guard` (revisión independiente de solo lectura).

Al abrir un workspace, NanoEditor copia este bundle a `<workspace>/.nano/opencode/`. El usuario puede editar esa copia: los cambios del workspace tienen prioridad sobre estos defaults. Para restaurar un fichero, elimínalo de `.nano/opencode/` o usa la acción **Restaurar** en la UI del agente (T-063).
