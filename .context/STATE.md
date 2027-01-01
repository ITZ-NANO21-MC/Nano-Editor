# STATE - NanoEditor

> Estado operativo del proyecto. Actualizar tras cada avance significativo.
> Última actualización: 2027-01-01

## 📍 Estado Actual

- **Fase activa:** Fase 3 — Extensibilidad, Snippets, Testing e IA (núcleo completado) + ADR-006 (implementada). Inventario vigente: **127 tareas = 117 numeradas + 10 humanas**; de las numeradas, **107 hechas, 2 descartadas (T-019, T-040) y 8 pendientes (T-046, T-087…T-090, T-101, T-105, T-107)**.
- **Módulo en curso:** Fase 3 y sus propuestas de Fase 4 completas: debugger/runner/plugins/Test Explorer, snippets/performance/agente, metodología SDD, sandbox, Tavily, lectura de URLs, CoT visible, progreso agéntico, artefactos, code review, regresión del loop, contrato de backends, OpenCode ACP, selector con fallback, catálogo OpenCode, auto-inyección, serialización por sesión, catálogo de modelos y tests de contrato/integración.
- **Siguiente bloque (secuencial desbloqueante):** T-105 → T-087 → T-088 → T-089 → T-090 → T-107 → T-101 → T-046. Completadas: T-099 → T-094 → T-103 → T-095 → T-102 → T-100 → T-097 → T-108 → T-109 → T-091 → T-093 → T-096 → T-092 → T-098 → T-076 → T-075 → T-104 → T-106. Ver `Docs/plans/2026-12-12-priority-sequence.md` (5 olas: base/edición, integridad, OpenCode-administra-NanoEditor, idioma, pesado/opcional). Luego Fase 4.
- **Versión del proyecto:** v4.0 (Modular Edition)
- **Rama Git actual:** `main`
- **Bloqueos:** 0 tareas bloqueadas por decisiones humanas (T-H101…T-H110 resueltas, ADR-005). ADR-006 quedó implementada (T-064…T-074). Las 8 tareas pendientes están **planificadas y priorizadas**, no bloqueadas: cadena P0 y cadenas P1/P2 (ver plan de prioridad). T-019, T-040 descartadas.

## 🐛 Bugs conocidos (de `Docs/bug_errores_refactorizacion.md`) — v4.0.1

| # | Bug | Severidad | Estado |
| :--- | :--- | :--- | :--- |
| 1 | Crash X11 `X_CreatePixmap` | 🔴 Crítica | ✅ Corregido (T-001) |
| 2 | Agente alucina (fallos de tool call) | 🔴 Alta | ✅ Corregido (T-002) |
| 3 | Doble registro de `terminal_run` | 🟠 Media | ✅ Corregido (T-003) |
| 4 | `grep`/tools devuelven salida vacía | 🟠 Media | ✅ Corregido (T-004) |
| 5 | CWD desincronizado con el workspace | 🟠 Media | ✅ Corregido (T-005) |
| 6 | `replace_file_content` altera indentación | 🟠 Media | ✅ Corregido (T-006) |
| 7 | `TypeError` en `bind` de Tkinter por `_substitute` en DebugPanel | 🟠 Media | ✅ Corregido (2026-12-02) |

**Nota:** bug #1 validado en entorno con display (T-H002) — 4 tests bajo X11 virtual (`tests/test_ui_smoke.py`).

## ✅ Última Acción

> Historial anterior: `Docs/archive/state-history.md`. Conservar aquí solo las 8 entradas más recientes.

- **Visor ACP y slash commands (2027-01-01):** T-106 — `ai/tui_adapters.py` (`TuiAdapter`/registry con `opencode-acp`, `opencode-cli` y stub `agy`, `CliSpec` y `session_key` aislado), `core/command_registry.py` (frontmatter `description`, `$ARGUMENTS`/`$1`, precedencia proyecto > global > ACP), eventos enriquecidos en `ai/opencode_backend.py` (`tool_call`, `tool_call_update`, `permission_request`) y tarjetas plegables + autocompletado `/` en `ui/ai_session_panel.py`. Visor solo presenta; aprobación sigue en backend. 108 passed en verificación dirigida.
- **Panel unificado «IA Chat» (2027-01-01):** T-104 — vista única sin `CTkTabview` con selector de 4 backends (`litellm`, `opencode` ACP, `opencode-cli`, `opencode-sdk` si está instalado), `GeminiClient` con backend fijado y filtro `<thinking>`, etiquetas sin «Gemini», contexto del proyecto implícito y *Modo proyecto* como botón explícito, y puente con el Nano-Agent («Delegar al agente» pasa prompt + resumen + `.nano/chat/last_chat_context.md`; «Ver en chat» restaura el panel). `AgentPanel` intacto. 10 tests TDD nuevos; 86 passed en verificación dirigida con Xvfb.
- **MCP automático en sesiones OpenCode (2026-12-31):** T-075 — `ai/nano_mcp_config.py` inyecta `mcp.servers.nanoeditor` vía `OPENCODE_CONFIG_CONTENT` en `AISessionPanel`/factory CLI y envía `mcpServers` en `session/new` de ACP, preservando servidores existentes; verificación de aprobación ✅/❌ (denegar por defecto, ejecutar tras aprobación). 9 tests TDD nuevos (`tests/test_mcp_autoconnect.py`, 9 passed bajo Xvfb) + 52 passed / 6 skipped en regresión acotada.
- **Dependencia opcional SDK (2026-12-31):** T-076 — `requirements-optional.txt` declara `opencode-python-sdk` (documentado en README y `Docs/TESTING_GUIDE.md`); `ai.backend._register_optional_sdk_backend()` registra `opencode-sdk` solo si el paquete está instalado, sin romper el arranque sin él. 4 tests TDD nuevos (`tests/test_optional_sdk_requirement.py`) + 34 passed / 4 skipped en regresión acotada de backends/sesión; relevo de Agy (sin cuota 429) registrado en `nano-bus`.
- **Ola 2 · file tree (2026-12-25):** T-092 — botones *Nuevo archivo*, *Nueva carpeta* y *Recargar*, watcher diferencial de 2 s cancelado en `destroy()`/`<Destroy>` sin reemitir `FOLDER_OPENED`, `reveal_file()`/`FileHandler.open_file()` sin fijar subcarpeta como raíz y caché de iconos con `weakref` por root Tk. Implementada por Agy en 3 pasos TDD y corregida por OpenCode tras `delivery-guard` (LISTO / riesgo BAJO, 2 BAJO no bloqueantes); 21 tests en `test_file_tree.py`, 3 en `test_icon_utils.py` y 58 passed en suite dirigida. Mergeada a `main` (`edafa97`).
- **Ola 2 · layout dinámico (2026-12-23):** T-096 — helper `_refresh_layout_weights()` en `core/editor_view.py` para redistribuir pesos de filas y `minsize` de columna del árbol al ocultar/mostrar terminal, panel IA o barra lateral, enganchado en `toggle_*`, `show_*`, `ui/menu_bar.py`, `ui/sidebar.py`, `core/file_handler.py` y `core/tasks/task_runner.py`. Re-verificada en `496f56f` y mergeada a `main` en `a6069ab`. 18 tests TDD nuevos (`tests/test_editor_layout.py`) + 28 de regresión (46 passed en `/home/nano/Documentos/dev-env`).
- **Ola 2 · recarga externa (2026-12-22):** T-093 — detección en segundo plano de archivos modificados en disco y recarga segura del buffer limpio preservando cursor/scroll; conflicto con aviso único si el buffer está sucio, tolerancia a ausente/ilegible y drenaje de resultados en el hilo de Tk. Delegada a Agy vía `nano-bus`, corregida tras auditoría `delivery-guard` (`23cd70e`), re-auditada LISTO / riesgo BAJO y mergeada en `d84e885`. 17 tests TDD nuevos; 35 passed dirigidos y suite completa 626 passed / 2 failed (1 preexistente y 1 flake de T-091 que pasa aislado).
- **Ola 2 iniciada (2026-12-22):** T-091 — `TestExplorer` sigue `WORKSPACE_CHANGED`, cancela ejecuciones activas y recrea `TestRunner` con el root activo (descubrimiento asíncrono y callbacks protegidos por generación). Delegada a Agy vía `nano-bus`, corregida tras auditoría `delivery-guard` (LISTO / riesgo BAJO), mergeada en `696e186`. 5 tests TDD nuevos; 21 passed en suite dirigida y ruff limpio.
- **Ola 6 completada (2026-12-20):** T-121…T-127 — scroll que sigue al cursor, undo seguro, Backspace por niveles, guías de indentación, enrutamiento de backend/modelo por función, autocompletado sin excepciones y sesión con tipografía y backends por rol. 7 tareas, 6 archivos nuevos de tests, 88 tests dirigidos en verde.
- **Sesión por proyecto (2026-12-16):** T-120 — un único `session.json` en la raíz del proyecto con su `workspace.json`, restauración del último workspace antes de los paneles y sin apuntar al repo de NanoEditor. 6 tests nuevos; sesiones antiguas de Arquitectura_patrones respaldadas.
- **Bibliotecas de snippets (2026-12-16):** T-118 (15 lenguajes nuevos, 25 en total, ~370 snippets) y T-119 (`prefix` declarado con prioridad sobre la clave, extensiones nuevas y nombres especiales). 33 tests nuevos; 109 tests de snippets/completación en verde.
- **Regresión de menú (2026-12-16):** T-117 — un clic real sobre un botón de la barra entrega el canvas interno del `CTkButton`; la guarda del binding del toplevel ahora comprueba ascendencia y ya no cierra el desplegable recién abierto. 1 test nuevo.

## ⏭️ Siguiente Acción

1. **Ola 3 (OpenCode administra NanoEditor):** T-105 — persistir historial de conversaciones en `.nano/chat/` y reanudar por backend (`LiteLLM`, CLI `--session`, ACP `sessionId`). Regla: no iniciar la N+1 hasta que la N pase tests y esté commiteada.
2. Después: ola 4 T-087 → T-088 → T-089 → T-090; ola 5 T-107 → T-101 → T-046.
3. Antes de declarar completado cualquier bloque, ejecutar la suite completa y reportar explícitamente los fallos conocidos.

## 🧪 Estado de Tests

- **Marcos:** pytest (**628 tests recopilados**, 2026-12-22, venv `/home/nano/Documentos/dev-env`, Python 3.12).
- **Última suite completa (2026-12-22):** **626 passed, 2 failed**. Fallos: `test_large_file_lexing_budget` (presupuesto de performance preexistente) y `test_old_runner_events_are_ignored_after_workspace_changed` (flake X11 de T-091 que pasa aislado y en suites dirigidas).
- **Fallos conocidos no bloqueantes:** `test_large_file_lexing_budget`, `test_extensions_header_buttons_stay_usable` (depende del `.nano/session.json` local), `test_async_highlighter_schedules_without_blocking` y `test_old_runner_events_are_ignored_after_workspace_changed` (intermitentes bajo carga de hilos/X11).
- **Convención:** reportar siempre venv, versión de Python y modo de display; detalle en `Docs/TESTING_GUIDE.md`.

## 📝 Notas

- El proyecto ya tenía documentación extensa en `Docs/` (antes `Informacion/`); se conserva como referencia histórica.
- Los `.bak` y `legacy/` no forman parte del código activo.
- **Variables de entorno:** `AI_BACKEND` (T-051) y `GROQ_API_KEY`/`OLLAMA_API_BASE` (T-055) ya están expuestas y documentadas en `.env.example`.
- **Validaciones V-1…V-4 resueltas:** ver `.tasks/TASKS.md` (bloque de propuestas) y `PLAN_IMPLEMENTACION_NANOEDITOR.md`; `ruff server` nativo sustituye a `ruff-lsp`.

**Tareas generadas para la fase actual**: 127 tareas (117 numeradas + 10 humanas completadas): Fase 3, propuestas de Fase 4, mantenimiento/UX, metodología SDD, ADR-006 y los bloques T-075/T-076, T-087…T-090, T-091…T-109 → ver `.tasks/TASKS.md`
**Tareas numeradas**: 117 total · 107 completadas · 2 descartadas (T-019, T-040) · 8 pendientes (T-046, T-087…T-090, T-101, T-105, T-107) · 0 bloqueadas
**Tareas humanas**: 10 completadas (T-H101 … T-H110 — ver `.tasks/HUMAN_TASKS.md`); decisiones registradas en ADR-005.
**Fase 2** (cerrada): 18 tareas (15 IA, 3 Humano) → ver `.tasks/TASKS_FASE2.md`