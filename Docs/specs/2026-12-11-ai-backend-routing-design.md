# Diseño: enrutamiento dual de IA, CLI de OpenCode y puente MCP

**Fecha:** 2026-12-11
**Estado:** aprobado en ADR-006
**ADR:** `.context/DECISIONS.md` → ADR-006
**Plan:** `Docs/plans/2026-12-11-ai-backend-routing.md`

## Intención

Permitir que, con OpenCode como backend, las funciones de texto usen el proveedor/modelo elegido en el desplegable del editor, mientras el Nano-Agent sigue usando el modelo configurado de OpenCode y su propia metodología. Además, integrar las tools de NanoEditor en una sesión interactiva de OpenCode dentro del editor, y dejar un contrato genérico para otras CLIs.

## Objetivos

1. Enrutamiento por tarea: asistencia vs agente.
2. Desplegable de OpenCode con todos los proveedores/modelos.
3. Caché JSON de modelos de LiteLLM tras «Refrescar modelos».
4. Fallback `ACP → CLI → SDK → LiteLLM`.
5. Servidor MCP que expone `ToolRegistry` a OpenCode.
6. Panel de sesión IA con modo OpenCode interactivo, separado de la terminal del editor.
7. Metodología por backend (SDD NanoEditor para LiteLLM; catálogo OpenCode para OpenCode).

## No objetivos

- Cambiar la configuración global de OpenCode.
- Quitar el backend LiteLLM ni el contrato `Backend`.
- Reemplazar el bucle ReAct del agente.
- Dar soporte MCP a CLIs que no lo implementen (para esas, se usará el `CliSpec`).

## Enfoques considerados

| Enfoque | Descartado / elegido | Motivo |
|---|---|---|
| Un único backend ACP para todo | Descartado | El modelo del desplegable no llega a ACP; hoy falla por `models.dev` |
| SDK único para todo | Descartado | No expone las tools de NanoEditor al agente ni sirve para CLIs arbitrarias |
| Parser de prosa de terminal | Descartado | Frágil frente a `--format json` |
| **Doble cliente + `opencode-cli` + MCP** | **Elegido** | Cumple el reparto sin romper contratos ni depender de la red |

## Arquitectura

```
                    AI_BACKEND
                       │
        ┌──────────────┴───────────────┐
        ▼                              ▼
  Cliente primario              Cliente de asistencia
  (Nano-Agent)                  (Explain/Fix/Docstring/Translate/
        │                       Optimize/autocompletado/snippets)
        │                              │
  ┌─────┴──────┐              ┌────────┴─────────┐
  │ litellm    │              │ litellm (igual)  │
  │ opencode   │              │ opencode-cli     │
  │  (ACP)     │              │  --model <OPENCODE_MODEL>
  └─────┬──────┘              └────────┬─────────┘
        │                              │
  SDD bundle NanoEditor          subprocess JSONL → texto
  o catálogo OpenCode            fallback → opencode-sdk → litellm

  Panel AI (modo OpenCode) ── PTY opencode
        │
        └─ mcp.servers.nanoeditor ──▶ ai/nano_mcp_server.py
                                       ├─ ToolRegistry
                                       └─ EventBus (Approve/Deny)
```

### Interfaces

- `Backend` (existente): `generate_content`, `chat_completion`, `stream_chat_completion`, `stream_content`.
- `AIClient.for_assistance() -> AIClient`: devuelve el cliente derivado.
- `OpenCodeCliBackend(Backend)`: construye argv desde `CliSpec` y `model`.
- `CliSpec`: `name`, `command`, `model_flag`, `prompt_mode`, `output_format`, `timeout`, `env`.
- `NanoMcpServer`: `tools/list`, `tools/call`.

## Flujo de asistencia con OpenCode

```bash
opencode run --format json \
  --model "opencode/hy4-flash-free" \
  --session <id> \
  --agent nano-assistant \
  -- '<prompt>'
```

Salida real verificada:

```json
{"type":"text","sessionID":"ses_...","part":{"type":"text","text":"hola",...}}
{"type":"step_finish","reason":"stop",...}
```

El adaptador acumula `part.text`, llama a `callback` con cada chunk y devuelve el texto final.

## Catálogos

- OpenCode: `opencode models` (3 proveedores conectados, 49 modelos) + `https://opencode.ai/inference/v1/models` (119 modelos, `owned_by: opencode`). Unión por proveedor; selección persistida en `OPENCODE_MODEL` (`proveedor/modelo`).
- LiteLLM: `.nano/model_catalog.json` con `{proveedor: [modelos], updated_at, source}`. El botón **🔄** hace refetch y guarda; el arranque lee del JSON si no está vencido.

## Metodología

| Backend | Inyección en el agente |
|---|---|
| `litellm` | `build_methodology_context()` → skills/comandos/agents del bundle SDD |
| `opencode` | `OpenCodeCatalog.prompt_prefix()` → skills/comandos/agents de OpenCode; **sin** bundle SDD |

La UI del bundle SDD avisará de que solo se aplica con LiteLLM; el catálogo OpenCode sigue gestionándose en su ventana.

## MCP y seguridad

- `tools/list` devuelve el manifiesto de `ToolRegistry` (nombre, descripción, JSON schema).
- `tools/call`: valida nombre y argumentos; emite `Events.MCP_TOOL_REQUEST`; para tools mutantes espera aprobación con timeout; ejecuta `ToolRegistry.execute_tool`.
- `workspace_root` se fija por entorno; se valida que las rutas estén dentro del workspace.
- Se bloquea la recursión `terminal_run` → `opencode`.
- El servidor se registra en la sesión interactiva vía `OPENCODE_CONFIG_CONTENT`, sin tocar la config global.

## Panel de sesión IA

- Mismo slot que hoy ocupa `GeminiPanel` (`core/editor_view.py`, fila inferior).
- Modos: `Gemini chat` (existente) y `OpenCode terminal` (PTY nuevo).
- `View → Toggle AI Panel` sigue alternando; tools: Reiniciar, Interrumpir, Limpiar, Cambiar modo.
- La terminal de comandos del editor queda intacta.

## Riesgos y mitigaciones

| Riesgo | Mitigación |
|---|---|
| Latencia del CLI en autocompletado | Reutilizar `--session`, una sola petición en vuelo, caché existente |
| `opencode` arranca su propio servidor y falla | Fallback a SDK y a LiteLLM con aviso |
| Proveedores con credenciales ausentes | Mostrar todos pero marcar disponibilidad; el modelo free usa la cuenta personal |
| Dependencia opcional del SDK ausente | Registro condicional; sin error si no está instalado |
| Doble ejecución de tools (OpenCode + NanoEditor) | Agente `nano-assistant` sin tools propias para funciones de texto |

## Dispatcher genérico de comandos (T-074)

Los comandos **no se hardcodean**: se descubren como archivos Markdown con frontmatter y se invocan como `/<nombre> [argumentos]` en el Nano-Agent, tanto con LiteLLM como con OpenCode.

Fuentes, en orden de prioridad (la última gana):

1. `~/.config/opencode/commands/*.md` (global de OpenCode).
2. `<workspace>/.opencode/commands/*.md` (copiados desde OpenCode).
3. `<workspace>/.nano/opencode/commands/*.md` (override del bundle SDD).
4. `<workspace>/.nano/commands/*.md` (creados en NanoEditor, **sin** configuración de OpenCode).
5. `OPENCODE_COMMANDS_PATH` (lista opcional de directorios adicionales).

Formato soportado (idéntico al de OpenCode):

```markdown
---
name: status
description: Marcar el estado de una tarea.
---
# /status

Uso: `/status <id> <estado>`.
Argumentos: $ARGUMENTS
```

- `ai/command_dispatcher.py`: `discover_commands(root)`, `resolve_command(text)` → prompt expandido o `None`, `list_commands()`.
- Sustitución de `$ARGUMENTS` por el texto tras `/nombre`; se conservan las plantillas con `{{...}}` como texto literal.
- Si el comando no existe, el agente responde con los nombres disponibles y su procedencia, sin ejecutar nada.
- `ai/agent.py` resuelve el comando **antes** de inyectar la metodología; un comando puede declarar `agent`/`model` en el frontmatter para esa llamada.
- Seguridad: nombre `[a-z0-9_-]+`, tamaño máximo, redacción de secretos, sin ejecución de shell: los comandos son prompts, no código.
- UI (`ui/methodology_window.py`): botón **Nuevo comando** crea `.nano/commands/<nombre>.md`; **Editar** funciona sobre cualquier fuente; la columna *origen* indica de dónde viene cada comando; **Refrescar** detecta comandos copiados desde OpenCode.

## Verificación

- CLI falsa que emite JSONL y comprueba `--model`/`--session`.
- Test de enrutamiento: asistencia → `opencode-cli`, agente → primario.
- Test de unión de catálogos y de caché JSON de LiteLLM.
- Test del MCP server con `FakeToolRegistry` y aprobación simulada.
- Test del panel con modo OpenCode sin lanzar proceso real (mock PTY).
