# Alineación metodológica, panel IA e historial — Plan de implementación

> **Para el ejecutor:** TDD por tarea (test que falla → fix mínimo → verificación → commit).
> Diseño: `Docs/specs/2026-12-12-methodology-alignment-design.md`.

**Goal:** que NanoEditor use la metodología express dentro de su Nano-Agent, tenga un solo panel de IA con nombres honestos y pueda continuar conversaciones guardadas.

**Architecture:** bundle `.opencode/` como fuente del catálogo SDD; `AIChatPanel` con `backend_for(role)`; persistencia en `.nano/chat/<id>.json`.

**Tech Stack:** Python, customtkinter, JSON, pytest.

## Global Constraints

- No modificar `opencode.json` ni credenciales.
- `.nano/` sigue ignorado por Git; los IDs de sesión no se versionan.
- Mantener aliases de compatibilidad para no romper imports.

## Review Focus

- El bundle del workspace debe ganar sobre los defaults.
- Un solo panel sin dejar dos conversaciones divergentess.
- Continuar una conversación con backend distinto no debe mezclar historiales.

---

### T-103: Sincronizar bundle SDD con la metodología express

**Files:** `.opencode/skills/`, `.opencode/commands/`, `.opencode/agents/delivery-guard.md`, `ai/sdd_catalog.py` (solo si hace falta), `tests/test_sdd_catalog.py`, `README.md`, `Docs/Guia_IA_Agent.md`, `.context/PATTERNS.md`

- [ ] **Step 1:** test que comprueba que el catálogo expone `security-check`, `task-coordinator`, `project-initializer`, `delivery-guard`, `/verify`, `/deliver`, `/flujo` y `/manual`. Expected: FAIL.
- [ ] **Step 2:** copiar las 9 skills esenciales, los 4 comandos nuevos y el agente; actualizar documentación.
- [ ] **Step 3:** verificar `pytest tests/test_sdd_catalog.py -q` y smoke de **Settings → Metodología del agente** bajo `DISPLAY=:0.0`.
- [ ] **Step 4:** commit `feat(sdd): sync agent bundle with express verification methodology`.

### T-104: Panel IA unificado y nombres neutrales

**Files:** `ui/ai_session_panel.py`, `ui/gemini_panel.py`, `ui/agent_panel.py`, `ui/menu_bar.py`, `core/editor_view.py`, `ui/sidebar.py`, `ui/about_window.py`, `tests/test_ai_session_panel.py`, `tests/test_ui.py`

- [ ] **Step 1:** test que comprueba una sola vista de chat con selector de backend, que no existen dos pestañas de conversación y que los botones «Delegar al agente» / «Ver en chat» pasan prompt+selección sin compartir estado. Expected: FAIL.
- [ ] **Step 2:** crear `AIChatPanel` (alias `GeminiPanel`), selector con `backend_for(role)`, renombrar `toggle_gemini` → `toggle_ai_panel` conservando alias, sustituir textos "Gemini" donde el proveedor sea otro, añadir etiquetas «IA Chat» / «Nano-Agent» y el puente en dos botones. `AgentPanel` sigue intacto como superficie de ejecución.
- [ ] **Step 3:** verificar tests de UI y smoke bajo `DISPLAY=:0.0`.
- [ ] **Step 4:** commit `refactor(ui): unify AI chat panel and clarify agent roles`.

### T-105: Historial persistente y continuación por backend

**Files:** `core/chat_history.py` (nuevo), `ui/ai_session_panel.py`, `ai/client.py`, `ai/opencode_cli_backend.py`, `core/session_manager.py`, `tests/test_chat_history.py`, `tests/test_ai_session_panel.py`

- [ ] **Step 1:** test round-trip: guardar conversación → recargar → continuar, para LiteLLM, CLI y ACP (servidor falso). Expected: FAIL.
- [ ] **Step 2:** implementar `ChatHistoryStore` en `.nano/chat/<id>.json`, selector en el panel, reanudación por backend con `--session`/`sessionId` y fallback a resumen, y compactación.
- [ ] **Step 3:** verificar tests de historial, suite de sesión y smoke de UI.
- [ ] **Step 4:** commit `feat(ai): persist chat history and resume conversations per backend`.
