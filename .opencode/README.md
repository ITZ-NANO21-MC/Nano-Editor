# Bundle SDD del agente

Este directorio contiene la metodología por defecto que NanoEditor ofrece al agente:

- `skills/`: guías de trabajo (SDD, flujo, pruebas, revisión).
- `commands/`: plantillas invocables (`/plan`, `/status`, `/test`, `/review`).
- `agents/`: perfil por defecto del agente.

Al abrir un workspace, NanoEditor copia este bundle a `<workspace>/.nano/opencode/`. El usuario puede editar esa copia: los cambios del workspace tienen prioridad sobre estos defaults. Para restaurar un fichero, elimínalo de `.nano/opencode/` o usa la acción **Restaurar** en la UI del agente (T-063).
