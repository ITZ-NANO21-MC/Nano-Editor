# Diseño: visor estructurado de TUI en el panel IA y terminal PTY extensible

**Fecha:** 2026-12-13
**Estado:** T-106 implementada (2027-01-01); T-107 pendiente
**Origen:** el usuario quiere ver en el panel el mismo proceso que ocurre en la TUI de OpenCode (tareas sobre archivos, comandos ejecutados y pensamiento), usar slash commands, y poder añadir otras TUI en el futuro (p. ej. `agy`).

## Intención

Hacer que el panel IA muestre el flujo real de una CLI de IA —pensamiento, llamadas a tools, archivos tocados, comandos ejecutados, permisos y respuesta— en lugar de solo el texto final. Preparar además una terminal PTY reutilizable para cualquier TUI, no solo OpenCode.

## Hallazgos verificados

- `ai/opencode_backend.py:132` ya recibe `session/update` y distingue `agent_message_chunk`, `agent_thought_chunk` (→ `<thinking>`) y `available_commands_update` (→ `OPENCODE_COMMANDS_UPDATED` con nombres de comandos). Los demás `sessionUpdate` se reenvían como `Events.OPENCODE_UPDATE` con el `kind`, pero el panel no los renderiza.
- `ai/opencode_cli_backend.py` solo parsea líneas JSONL de texto: **pierde pensamiento y tool calls**. Es el fallback, no la fuente rica.
- `ai/cli_contract.py` define `CliSpec` (command, model_flag, prompt_mode, output_format, timeout, env): base ya existente para un registro genérico de CLIs.
- `~/.config/opencode/commands/` tiene 29 comandos (incluidos `/verify`, `/deliver`, `/flujo`, `/manual`); `.opencode/commands/` del proyecto puede añadir otros. Hoy no hay expansor de `$ARGUMENTS` en NanoEditor.
- `terminal/panel.py` tiene 7 built-ins (`clear`, `cd`, `help`, `ls`, `pwd`, `exit/quit`, `echo`) y ejecuta externos con `shell -c` sobre **pipes** (`terminal/process.py:35`). **No hay PTY**: una TUI full-screen no funciona. No es tanto una lista blanca como ausencia de TTY.
- `pexpect` está disponible; `pyte` no está instalado (dependencia nueva → riesgo ALTO, requiere aprobación).

## Decisiones

1. **T-106 — Visor estructurado y comandos**:
   - `ai/tui_adapters.py`: contrato `TuiAdapter` con capacidades (`streams_events`, `supports_slash`, `supports_permissions`, `supports_pty`) y registro por ID. Adapters iniciales: `opencode-acp` (rico), `opencode-cli` (texto), y un stub `agy` preparado para el futuro. `CliSpec` se reutiliza para la invocación.
   - `core/command_registry.py`: parsea `~/.config/opencode/commands/*.md` y `.opencode/commands/*.md`, extrae `description`, expande `$ARGUMENTS` y `$1`, y fusiona con los comandos anunciados por ACP. Precedencia: proyecto > global > eventos ACP.
   - `ui/ai_session_panel.py`: tarjetas de evento (pensamiento plegable, tool call con archivo/comando/resultado, petición de permiso ✅/❌, respuesta) y autocompletado de `/` en el input.
   - El visor es **presentación**: la ejecución y aprobación siguen en el backend ACP/CLI.
2. **T-107 — Terminal PTY reutilizable (largo plazo)**:
   - `terminal/pty_backend.py`: backend PTY con `pexpect.spawn`, `resize(cols, rows)` y reenvío de teclado; render ANSI con `pyte` (previo OK para la dependencia) o parser limitado si se rechaza.
   - `ui/ai_session_panel.py`: botón «Abrir TUI» que elige un adapter registrado (`opencode`, `agy`, …) y acopla el widget de terminal; alternativamente abre la terminal integrada de NanoEditor.
   - `core/tui_registry.py`: registry de comandos de arranque por TUI, con perfil de permisos y directorio de trabajo. Lanzar una TUI con PTY se clasifica **riesgo ALTO** (acceso de shell) y requiere aprobación explícita.
   - La terminal deja de estar limitada a 7 built-ins: gana un backend PTY genérico, manteniendo el backend por pipes para comandos puntuales.

## No objetivo

- No emular ratón ni pantalla alterna completa en la primera entrega del visor (T-106).
- No añadir `pyte` sin aprobación del usuario.
- No modificar `~/.config/opencode/opencode.json`.
- No mezclar historiales entre TUI (cada adapter tiene su propio `session_id`).

## Arquitectura

```
        ┌─ opencode-acp (ACP: thought/tool/permission/slash)
TuiAdapter registry ─┼─ opencode-cli (JSONL: texto + expansión local)
        └─ agy (stub → mismo contrato)
                 │
                 ▼
      AISessionPanel: tarjetas de evento / input con '/' / aprobación
                 │
                 └─ (T-107) PTYBackend + TuiRegistry → terminal integrable
```

## Verificación

- Test con servidor ACP falso que emite todos los `sessionUpdate`: comprueba que el panel crea tarjetas de pensamiento, tool, permiso y respuesta.
- Test de `CommandRegistry`: expansión de `$ARGUMENTS`/`$1` y precedencia proyecto > global.
- Test de `TuiAdapter` registry: adapters `opencode-acp`, `opencode-cli` y stub `agy` con capacidades correctas.
- Test de `PTYBackend` con una TUI falsa (arranque, resize, entrada, salida).
- Smoke de UI bajo `DISPLAY=:0.0`.
