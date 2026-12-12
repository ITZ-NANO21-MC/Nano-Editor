# AI Backend Routing & MCP Bridge Implementation Plan

> **Para el ejecutor:** implementar tarea por tarea con TDD (test que falla → fix mínimo → verificación). steps usan checkbox (`- [ ]`).
> Diseño: `Docs/specs/2026-12-11-ai-backend-routing-design.md` · Decisión: ADR-006 en `.context/DECISIONS.md`.

**Goal:** Repartir el uso de IA entre un cliente primario (Nano-Agent) y un cliente de asistencia (funciones de texto), integrar OpenCode por CLI y SDK como fallback, exponer las tools de NanoEditor vía MCP y generalizar los comandos del agente.

**Architecture:** El contrato `Backend` no cambia. Se añaden `opencode-cli` (subproceso `opencode run --format json --model ...`) y un cliente de asistencia inyectado en `AIAssistant`/`AICompletionEngine`/`generate_snippet`. Un servidor MCP local expone `ToolRegistry` a la sesión interactiva de OpenCode en el panel IA.

**Tech Stack:** Python 3.11+, customtkinter, `httpx`, `opencode` CLI, MCP sobre stdio, dependencia opcional `opencode-python-sdk`.

## Global Constraints

- No modificar `~/.config/opencode/opencode.json`; configuración por `OPENCODE_CONFIG_CONTENT`/banderas.
- `AI_BACKEND=litellm` sigue siendo el default; OpenCode opcional.
- Toda llamada a modelos pasa por `ai/client.py`; prompts en `ai/prompts.py`.
- Nombres en inglés, textos de usuario en español (ver `PATTERNS.md`).
- Secretos: nunca loguearlos; usar `config.py`/`.env`.
- Los modelos free usan la cuenta personal de OpenCode, sin `OPENCODE_API_KEY`.

## Review Focus

- `opencode models` devuelve menos proveedores de los esperados → unión con Console API; test con ambas fuentes.
- `🔄 Refrescar modelos` sin persistir → escritura atómica de `.nano/model_catalog.json`; test de round-trip.
- Autocompletado por CLI con latencia → reutilizar `--session` y una sola petición en vuelo; test con CLI falsa.
- Comando copiado de OpenCode con `$ARGUMENTS` → expansión correcta; test con directorios temporales.
- MCP `tools/call` sobre工具 mutante sin aprobación → EventBus + timeout; test de aprobación denegada.

---

### Task T-064: Adaptador `opencode-cli` y `CliSpec`

**Files:** `ai/cli_contract.py` (nuevo), `ai/opencode_cli_backend.py` (nuevo), `ai/backend.py`, `tests/test_opencode_cli_backend.py` (nuevo)

- [ ] **Step 1: Write failing test** — CLI falsa que imprime JSONL (`type:text`, `sessionID`, `step_finish`); asserts: se pasa `--model` y `--format json`, `generate_content` devuelve el texto acumulado y llama a `callback` con chunks.
- [ ] **Step 2: Run to verify it fails** — `pytest tests/test_opencode_cli_backend.py -q`. Expected: FAIL, módulo no existe.
- [ ] **Step 3: Implement** — `CliSpec(name, command, model_flag, prompt_mode, output_format, timeout, env)`; `OpenCodeCliBackend(Backend)` con `generate_content/chat_completion/stream_chat_completion/stream_content` sobre `subprocess.Popen`, cwd=workspace, `--session` reutilizable, parser JSONL tolerante.
- [ ] **Step 4: Run to verify it passes** — Expected: PASS.
- [ ] **Step 5: Commit** — `feat(ai): add generic CLI backend contract and opencode-cli adapter`

### Task T-065: Catálogo completo de OpenCode

**Files:** `ai/opencode_models.py`, `ui/sidebar.py`, `tests/test_opencode_models.py`

- [ ] **Step 1: Write failing test** — monkeypatch CLI (3 proveedores) y Console API (119 modelos); asserts unión con `opencode` como proveedor y sin duplicados.
- [ ] **Step 2: Run to verify it fails** — Expected: FAIL.
- [ ] **Step 3: Implement** — `list_models()` combina `opencode models` + `https://opencode.ai/inference/v1/models` (timeout, caché 60 s); `clear_cache()`; UI muestra todos los proveedores y guarda `OPENCODE_MODEL` como `proveedor/modelo`.
- [ ] **Step 4: Run to verify it passes** — Expected: PASS.
- [ ] **Step 5: Commit** — `feat(ui): show all OpenCode providers and models`

### Task T-066: Caché JSON de modelos LiteLLM

**Files:** `ai/model_catalog.py`, `ui/sidebar.py`, `tests/test_model_catalog_cache.py` (nuevo)

- [ ] **Step 1: Write failing test** — guardar catálogo, leerlo, simular JSON inválido y vencimiento; asserts fallback sin romper UI.
- [ ] **Step 2: Run to verify it fails** — Expected: FAIL.
- [ ] **Step 3: Implement** — `save_cached_models()`, `load_cached_models()` en `.nano/model_catalog.json` con `updated_at`/`source`; `refresh_models()` guarda y recarga desde JSON.
- [ ] **Step 4: Run to verify it passes** — Expected: PASS.
- [ ] **Step 5: Commit** — `feat(ui): persist refreshed LiteLLM model catalog to JSON`

### Task T-067: Cliente de asistencia

**Files:** `ai/client.py`, `ai/assistant.py`, `ai/completion.py`, `ai/snippet_generator.py`, `tests/test_assistant_routing.py` (nuevo)

- [ ] **Step 1: Write failing test** — con `AI_BACKEND=opencode`, `AIClient.for_assistance()` debe resolver `opencode-cli` con `OPENCODE_MODEL`; con `litellm`, debe resolver `litellm`; el agente no cambia.
- [ ] **Step 2: Run to verify it fails** — Expected: FAIL.
- [ ] **Step 3: Implement** — `AIClient.for_assistance()`; `AIAssistant(client=...)`; `AICompletionEngine(client=...)`; `generate_snippet(client=..., model=...)`.
- [ ] **Step 4: Run to verify it passes** — Expected: PASS.
- [ ] **Step 5: Commit** — `feat(ai): route text-assistance functions through derived backend`

### Task T-068: Metodología por backend

**Files:** `ai/agent.py`, `ui/methodology_window.py`, `tests/test_methodology_routing.py` (nuevo)

- [ ] **Step 1: Write failing test** — con backend `opencode`, `build_methodology_context` no debe llamarse; con `litellm`, sí. Expected: FAIL.
- [ ] **Step 2: Implement** — condicionar inyección del bundle SDD a `AI_BACKEND == litellm`; aviso en MethodologyWindow.
- [ ] **Step 3: Verify** — Expected: PASS.
- [ ] **Step 4: Commit** — `refactor(ai): apply SDD bundle only with LiteLLM backend`

### Task T-069: Fallback `opencode-sdk`

**Files:** `ai/backend.py`, `requirements-optional.txt` o documentación de dependencia, `tests/test_backend_fallback.py`

- [ ] **Step 1: Write failing test** — ACP y CLI fallan; con SDK disponible debe responder; sin SDK debe caer a litellm sin excepción.
- [ ] **Step 2: Implement** — factory condicional `opencode-sdk` usando `opencode-python-sdk` (`OpencodeServer` + `session.run`), registrado solo si importa; cadena `ACP → CLI → SDK → litellm`.
- [ ] **Step 3: Verify** — Expected: PASS.
- [ ] **Step 4: Commit** — `feat(ai): add optional opencode-sdk fallback`

### Task T-070: Servidor MCP de NanoEditor

**Files:** `ai/nano_mcp_server.py` (nuevo), `event_bus.py`, `tests/test_nano_mcp_server.py` (nuevo)

- [ ] **Step 1: Write failing test** — `tools/list` devuelve manifiesto; `tools/call` ejecuta tool de solo lectura; tool mutante sin aprobación devuelve error y no ejecuta.
- [ ] **Step 2: Implement** — servidor stdio MCP: `tools/list`, `tools/call`, validación de nombre/rutas, `Events.MCP_TOOL_REQUEST` + timeout, `ToolRegistry.execute_tool`.
- [ ] **Step 3: Verify** — Expected: PASS.
- [ ] **Step 4: Commit** — `feat(mcp): expose NanoEditor tools to OpenCode`

### Task T-071: Panel IA con modo OpenCode interactivo

**Files:** `ui/ai_session_panel.py` (nuevo), `core/editor_view.py`, `ui/menu_bar.py`, `tests/test_ai_session_panel.py` (nuevo)

- [ ] **Step 1: Write failing test** — el panel alterna modos Gemini/OpenCode; el modo OpenCode crea PTY con `OPENCODE_CONFIG_CONTENT` y no toca la terminal del editor.
- [ ] **Step 2: Implement** — generalizar `GeminiPanel` en `AISessionPanel` con dos modos; toolbar Reiniciar/Interrumpir/Limpiar; actualizar `toggle_gemini` y `update_theme`.
- [ ] **Step 3: Verify** — Expected: PASS.
- [ ] **Step 4: Commit** — `feat(ui): add interactive OpenCode mode to AI panel`

### Task T-072: UI de estados y proveedores

**Files:** `ui/sidebar.py`, `ui/methodology_window.py`, `ui/opencode_catalog_window.py`

- [ ] **Step 1: Write failing test** — la UI muestra avisos de backend, procedencia de catálogo y estado del fallback.
- [ ] **Step 2: Implement** — etiquetas de estado en AI Settings, columna *origen* en Methodology, aviso «solo con LiteLLM», catálogo OpenCode separado.
- [ ] **Step 3: Verify** — Expected: PASS.
- [ ] **Step 4: Commit** — `feat(ui): clarify backend, catalog and methodology status`

### Task T-073: Tests de integración y documentación

**Files:** `README.md`, `.context/STATE.md`, `.context/PATTERNS.md`, `.context/ROADMAP.md`, `Docs/Guia_*`

- [ ] **Step 1:** suite completa con CLI/SDK/MCP simulados; reportar fallos preexistentes conocidos.
- [ ] **Step 2:** documentar flujo, catálogos, MCP, panel y limitaciones.
- [ ] **Step 3: Commit** — `docs(ai): document backend routing, CLI bridge and MCP`

### Task T-074: Dispatcher genérico de comandos

**Files:** `ai/command_dispatcher.py` (nuevo), `ai/agent.py`, `ui/methodology_window.py`, `tests/test_command_dispatcher.py` (nuevo)

- [ ] **Step 1: Write failing test** — comandos en 4 directorios (incluido `.nano/commands/`), precedence, `$ARGUMENTS`, nombre desconocido, secretos redactados. Expected: FAIL.
- [ ] **Step 2: Implement** — `discover_commands(root)`, `resolve_command(text)`, `list_commands()`; frontmatter `name`/`description`/`agent`/`model`; integración en `ai/agent.py` antes de la metodología; botón **Nuevo comando** en la UI.
- [ ] **Step 3: Verify** — Expected: PASS; verificar que un comando copiado de OpenCode y uno creado en NanoEditor aparecen igual.
- [ ] **Step 4: Commit** — `feat(agent): dispatch any SDD command from workspace or OpenCode directories`
