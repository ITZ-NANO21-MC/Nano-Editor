# Visor de TUI en el panel IA — Plan de implementación

> **Para el ejecutor:** TDD por tarea (test que falla → fix mínimo → verificación → commit).
> Diseño: `Docs/specs/2026-12-13-tui-panel-viewer-design.md`.

**Goal:** mostrar en el panel el proceso real de la CLI (pensamiento, tools, comandos, permisos), soportar slash commands y preparar una terminal PTY para varias TUI.

**Architecture:** `TuiAdapter` + `CommandRegistry` + tarjetas de evento en `AISessionPanel`; después `PTYBackend` + `TuiRegistry`.

**Tech Stack:** Python, customtkinter, ACP/JSON-RPC, pexpect, pytest.

## Global Constraints

- Reutilizar `Events.OPENCODE_UPDATE` y `OPENCODE_COMMANDS_UPDATED`; no romper el panel actual.
- El visor no ejecuta nada: solo presenta eventos y delega aprobación al backend.
- No añadir dependencias sin aprobación (regla de riesgo ALTO).
- Un `session_id` por adapter; nunca mezclar conversaciones entre TUI.

## Review Focus

- Los eventos ACP ricos no deben degradarse al fallback CLI salvo que falle ACP.
- Slash commands con `$ARGUMENTS` y precedencia proyecto > global.
- La terminal PTY no debe quedar atada a OpenCode.

---

### T-106: Visor estructurado y slash commands

**Files:** `ai/tui_adapters.py` (nuevo), `core/command_registry.py` (nuevo), `ui/ai_session_panel.py`, `tests/test_tui_adapters.py`, `tests/test_command_registry.py`, `tests/test_ai_session_panel.py`, `Docs/Guia_IA_Agent.md`

- [x] **Step 1:** tests con servidor ACP falso que emite `agent_thought_chunk`, `tool_call`, `permission_request` y `available_commands_update`; comprobar que el panel crea una tarjeta por evento y que `/` autocompleta comandos. Expected: FAIL.
- [x] **Step 2:** implementar `TuiAdapter`/registry (incluido stub `agy`), `CommandRegistry` con expansión `$ARGUMENTS`/`$1`, y las tarjetas en `AISessionPanel`.
- [x] **Step 3:** verificar `pytest tests/test_tui_adapters.py tests/test_command_registry.py tests/test_ai_session_panel.py -q` y smoke bajo `DISPLAY` (108 passed en verificación dirigida bajo Xvfb).
- [x] **Step 4:** commit `feat(ui): render OpenCode ACP events and slash commands in AI panel`.

### T-107: Terminal PTY integrable para varias TUI (largo plazo)

**Files:** `terminal/pty_backend.py` (nuevo), `core/tui_registry.py` (nuevo), `ui/ai_session_panel.py`, `terminal/panel.py`, `tests/test_pty_backend.py`, `tests/test_tui_registry.py`

- [ ] **Step 1:** pedir aprobación explícita para `pyte` (riesgo ALTO por dependencia nueva); si se rechaza, usar el parser ANSI limitado existente. Test con TUI falsa: arranque, resize y entrada; Expected: FAIL.
- [ ] **Step 2:** implementar `PTYBackend` sobre `pexpect`, `TuiRegistry` con perfiles (`opencode`, `agy`), botón «Abrir TUI» en el panel y soporte de PTY en `terminal/panel.py` sin romper el backend por pipes.
- [ ] **Step 3:** verificar tests de PTY, suite de terminal y smoke bajo `DISPLAY=:0.0`.
- [ ] **Step 4:** commit `feat(terminal): add reusable PTY backend for AI TUIs`.
