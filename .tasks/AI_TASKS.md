# TAREAS IA - NanoEditor (Fase 3)

> **Instantánea histórica (63 tareas de las Partes 1 y 2 + T-057…T-063): 60 completadas, 2 descartadas, 0 pendientes en ese bloque.**
> **Fuente de verdad vigente:** `.tasks/TASKS.md` (117 tareas numeradas: 104 completadas, 2 descartadas, 11 pendientes) · Tareas humanas: `.tasks/HUMAN_TASKS.md`.

## Pendientes vigentes (según `.tasks/TASKS.md`, 2026-12-31)

- [ ] **T-075**: MCP automático en sesión OpenCode (`OPENCODE_CONFIG_CONTENT` + `mcpServers` en ACP)
- [ ] **T-104**: Unificar las dos pestañas de `AISessionPanel` en «IA Chat» y renombrar etiquetas engañosas
- [ ] **T-106**: Visor estructurado de eventos ACP y slash commands con registro extensible de TUI
- [ ] **T-105**: Persistir historial de conversaciones en `.nano/chat/` y reanudar por backend
- [ ] **T-087**: Infraestructura i18n (`i18n.py`, `locales/es.json`/`en.json`, `LANGUAGE`)
- [ ] **T-088**: Traducir menús, paneles y diálogos con `t(...)` y actualizar en caliente
- [ ] **T-089**: Directiva `RESPONSE_LANGUAGE=es` en prompts y backends OpenCode
- [ ] **T-090**: Documentar idiomas y actualizar paneles About/Shortcuts
- [ ] **T-107**: Terminal PTY integrable en el panel IA (`pexpect` + render ANSI)
- [ ] **T-101**: Adaptador LSP opcional por lenguaje (JSON-RPC stdio bajo demanda)
- [ ] **T-046**: Caché de respuestas frecuentes (sólo lectura, TTL 1 h)

## Detalle histórico de las Partes 1 y 2

### Parte 1 — Cierre del debugger + base del runner de tests (12/12 ✅)

- [x] **T-001**: Botón "Recargar configuraciones" de `launch.json` en el panel de debug (depende de: -)
- [x] **T-002**: "Run" ejecuta la entrada de la configuración seleccionada (depende de: T-001)
- [x] **T-003**: Breakpoints con ruta completa en tooltip (depende de: -)
- [x] **T-004**: Selector de scope locals/globals en el inspector de variables (depende de: -)
- [x] **T-005**: Watch expressions en el frame pausado (depende de: T-004)
- [x] **T-006**: Popup de valores largos con wrap (depende de: -)
- [x] **T-007**: Argumentos de cada frame en el call stack (depende de: -)
- [x] **T-008**: Comandos pdb manuales en la consola de debugging (depende de: -)
- [x] **T-009**: Conversión de iconos a `CTkImage` (PIL) + soporte HiDPI (depende de: -)
- [x] **T-010**: Tests de regresión de las mejoras UX del debugger (depende de: T-001…T-009)
- [x] **T-028**: `core/testing/test_runner.py` — discovery y ejecución en hilo (depende de: -)
- [x] **T-029**: Modelo de resultados de test (depende de: T-028)

### Parte 2 — Extensibilidad (plugins) + Test Explorer y cobertura (12/12 ✅)

- [x] **T-011**: `plugins/plugin_api.py` — API pública de plugins (depende de: -)
- [x] **T-012**: `plugins/plugin_manager.py` — discovery y carga/descarga (depende de: T-011)
- [x] **T-013**: Registro de comandos de plugins en la UI (depende de: T-011)
- [x] **T-014**: Hot-reload de plugins (depende de: T-012)
- [x] **T-015**: Dependencias y conflictos entre plugins (depende de: T-011, T-012)
- [x] **T-016**: `ui/extensions_panel.py` (depende de: T-012, T-013)
- [x] **T-017**: Import de themes VSCode y aplicación en runtime (depende de: T-012)
- [x] **T-020**: Tests del núcleo del sistema de plugins (depende de: T-012, T-014, T-015, T-016, T-017)
- [x] **T-030**: `ui/test_explorer.py` — árbol de tests y resultados en vivo (depende de: T-028, T-029)
- [x] **T-031**: Integración de `coverage.py` (depende de: T-028)
- [x] **T-032**: Visualización de cobertura en el editor (depende de: T-031)
- [x] **T-033**: Tests de integración/E2E del runner (depende de: T-028, T-029)

### Parte 3 — Snippets + performance + bucle del agente (12)

- [x] **T-021**: `core/snippets/snippet_manager.py` — motor de parsing (depende de: -)
- [x] **T-022**: Biblioteca de snippets por lenguaje (depende de: T-021)
- [x] **T-023**: Variables contextuales de snippet (depende de: T-021)
- [x] **T-024**: Import de snippets de VSCode (depende de: T-021, T-022)
- [x] **T-025**: UI de inserción de snippets con placeholders (depende de: T-021, T-022, T-023)
- [x] **T-027**: Tests de snippets (depende de: T-021, T-022, T-023, T-024, T-025)
- [x] **T-034**: Tests de performance — import de núcleo, lexing de archivo grande, scheduling asíncrono, guard de tamaño (depende de: -)
- [x] **T-035**: Persistencia del histórico y configuración del runner — `.nano/testing/*.json`, selector en Test Explorer (depende de: T-029, T-030)
- [x] **T-036**: Bucle de `tool_calls` hasta cumplir el objetivo — `GoalTracker`, reintentos por error y sin plan externo (depende de: -)
- [x] **T-039**: Tool `notify_user` — notificación no bloqueante vía `USER_NOTIFICATION` (depende de: -)
- [x] **T-042**: Auto-Bug Detection — `ai/bug_detector.py` + tool `detect_terminal_bug` + análisis automático en el agente (depende de: T-036)
- [x] **T-043**: Explicación dinámica — `ai/bug_explainer.py` + tool `explain_terminal_error` + evento en agente (depende de: T-042)

### Parte 4 — Features avanzadas de IA y plugins (5 ejecutables + 2 descartadas)

- [x] **T-018**: Sandboxing de plugins — validación AST + `PluginContext.read_workspace_file` + bloqueo en `PluginManager` (depende de: T-012)
- [x] **T-026**: Generación de snippets con IA — `ai/snippet_generator.py` + tool `create_snippet` + biblioteca `.nano/snippets` (depende de: T-021)
- [x] **T-037**: Tool `search_web` con Tavily (`SEARCH_API_KEY`), payload mínimo y resultados normalizados (depende de: -)
- [x] **T-038**: Tool `read_url_content`, fetch seguro y extracción de texto (depende de: -)
- [x] **T-041**: Bucle CoT explícito con streaming visible, bloques `<thinking>` cortos y tool calls acumulados — depende de T-036
- [x] **T-044**: Panel de Progreso Agéntico con hitos por paso y barra de avance (depende de: T-036)
- [x] **T-045**: Visor de artefactos con descubrimiento en `.nano/artifacts`, eventos `artifact_ready` y apertura en editor (depende de: T-036)
- [ ] **T-046**: Cache de respuestas frecuentes (sólo lectura, TTL 1 h)
- [x] **T-047**: Code review automático con prompt mínimo, secretos redactados y evento `code_reviewed` — depende de T-036
- [x] **T-048**: Tests de regresión del loop y output; corrige persistencia de fallos en `GoalTracker` (depende de: T-036)

### Propuestas de Fase 4 — backend OpenCode / skills / modelos (0 pendientes)

> Volcadas desde `/sdcard/Documents/Inf_repair/PLAN_TAREAS_PROPUESTAS.md`. LiteLLM sigue siendo el backend por defecto.

- [x] **T-049**: `ai/backend.py` — contrato `Backend`, `LiteLLMBackend` y factory lazy (depende de: -)
- [x] **T-050**: `OpenCodeBackend` sobre ACP real (depende de: T-049)
- [x] **T-051**: Selector de backend en `SettingsPanel` + evento `AI_BACKEND_CHANGED` (depende de: T-049)
- [x] **T-052**: `ai/opencode_catalog.py` — skills/comandos y selección manual (depende de: T-050)
- [x] **T-053**: Auto-inyección de skills con aviso, máx. 1-2 (depende de: T-052)
- [x] **T-054**: Serialización por sesión ACP (depende de: T-050)
- [x] **T-055**: `ai/model_catalog.py` — modelos locales + listado vivo + `GROQ_API_KEY` (depende de: -)
- [x] **T-056**: Tests de contrato e integración de backends y catálogos (depende de: T-049, T-050, T-052, T-054, T-055)

## Mantenimiento y UX (registradas 2026-12-03)

- [x] **T-057**: Sanitizar autocompletado IA — filtrar errores/cuotas/timeouts/tracebacks antes de insertar; no mostrar texto no-código en ghost/popup; tests (depende de: -)
- [x] **T-058**: File tree — refrescar/revelar al cambiar proyecto, directorio o archivo activo; suscribir eventos necesarios; tests de regresión (depende de: -)
- [x] **T-059**: GUI — limitar temas de sintaxis y fuentes a lista curada de “más usados”; si se añade familia de fuente, usar lista corta (depende de: -)

## Metodología SDD para el agente

- [x] **T-060**: Bundle `.opencode/` + copia editable en `.nano/opencode/`; 4 tests (depende de: -)
- [x] **T-061**: `ai/sdd_catalog.py` — defaults + overrides e inyección de 1-2 skills con aviso y redacción de secretos (depende de: T-060)
- [x] **T-062**: Plan visible obligatorio en `.nano/agent_task.md` con estados, actividad tras cada tool y apertura en editor (depende de: T-060)
- [x] **T-063**: UI para activar/editar/restaurar skills, commands y agents (depende de: T-060, T-061, T-062)

## Bloqueadas

_Ninguna tarea IA queda bloqueada por dependencias o decisiones humanas (ADR-005). T-019 y T-040 figuran en **Descartadas**._

> 0 bloqueadas por decisiones humanas: las 10 decisiones (T-H101…T-H110) están resueltas. Bloque de propuestas cerrado con T-056. Las Partes 1-4 y las propuestas de Fase 4 están completas.

## Completadas

- [x] **Parte 1 (12 tareas)**: T-001…T-010, T-028, T-029 — ver `.tasks/TASKS.md`.
- [x] **Parte 2 (12 tareas)**: T-011…T-017, T-020, T-030…T-033 — ver `.tasks/TASKS.md`.
- [x] **T-021**: `core/snippets/snippet_manager.py` — parser `$1`/`${1:default}`, expansión con valores y spans; 8 tests.
- [x] **T-022**: `core/snippets/snippet_library.py` + `library/*.json` — biblioteca por lenguaje (10 lenguajes), loader con validación y detección por extensión; 7 tests.
- [x] **T-023**: `core/snippets/snippet_variables.py` — variables `TM_FILENAME`/clase/función con contexto y expansión; 7 tests.
- [x] **T-024**: `core/snippets/vscode_importer.py` — import `.code-snippets` con JSONC, scopes y `global`; 5 tests.
- [x] **T-025**: `ui/snippet_popup.py` + `core/text_area.py` — popup con `Ctrl+Shift+Space`, inserción con placeholders y navegación Tab/Esc; 4 tests.
- [x] **T-027**: `tests/test_snippets_integration.py` — integración motor + biblioteca + variables + import VSCode; 5 tests.
- [x] **T-034**: `tests/test_performance.py` — presupuesto de import, lexing de ~0.9 MB, scheduling asíncrono y guard de tamaño; 4 tests.
- [x] **T-035**: `core/testing/test_history.py` + `TestRunner`/`TestExplorer` — config y últimas ejecuciones en `.nano/testing`; 5 tests.
- [x] **T-036**: `ai/agent.py` + `ai/prompts.py` — bucle hasta consecución con reintentos y sin plan externo; 5 tests.
- [x] **T-057**: Sanitizar autocompletado IA — filtra errores/cuotas/timeouts/tracebacks antes de insertar en ghost/popup.
- [x] **T-058**: File tree — reveal/refresh al cambiar workspace, tab o archivo abierto; suscripciones a eventos y tests de regresión.
- [x] **T-059**: GUI — temas de sintaxis y fuentes curados (“más usados”), selector de familia de fuente sin enumerar fuentes del sistema.
- [x] **T-060**: `.opencode/` bundle SDD + `ai/methodology_bundle.py` — skills/commands/agents copiados a `.nano/opencode/`.
- [x] **T-061**: `ai/sdd_catalog.py` — catálogo defaults/workspace, inyección de 1-2 skills y redacción de secretos; 5 tests.
- [x] **T-062**: `ai/task_plan.py` + `AIAgent` + `AgentPanel` — plan visible con estados y actividad tras cada acción; 5 tests.
- [x] **T-063**: `ui/methodology_window.py` + catálogo editable — listar/activar/editar/restaurar; 5 tests.
- [x] **T-039**: `notify_user` + `Events.USER_NOTIFICATION` — avisos no bloqueantes en la UI; 3 tests.
- [x] **T-042**: `ai/bug_detector.py` + tool `detect_terminal_bug` + detección automática en `AIAgent`; 6 tests.
- [x] **T-043**: `ai/bug_explainer.py` + tool `explain_terminal_error` + explicación automática en `AIAgent`; 5 tests.
- [x] **T-018**: `plugins/plugin_sandbox.py` + validación en `PluginManager` y lectura segura en `PluginContext`; 12 tests.
- [x] **T-026**: `ai/snippet_generator.py` + tool `create_snippet`, prompt mínimo y biblioteca `.nano/snippets`; 5 tests.
- [x] **T-037**: `ai/web_search.py` + tool `search_web`, Tavily con `SEARCH_API_KEY`; 6 tests.
- [x] **T-038**: `ai/url_reader.py` + tool `read_url_content`, validación SSRF, extracción de texto y errores amigables; 6 tests.
- [x] **T-041**: `AIClient.stream_chat_completion()` + `ThinkingStream`, eventos `thinking_delta`, UI con label incremental y prompt con `<thinking>` corto; 6 tests.
- [x] **T-044**: `ui/task_progress.py` + barra/hitos en `AgentPanel`, separadores `STEP n` y refresco desde `.nano/agent_task.md`; 5 tests.
- [x] **T-045**: `ai/artifacts.py` + `ui/artifact_viewer.py`, descubrimiento en `.nano/artifacts`, evento `artifact_ready` y apertura en editor; 4 tests.
- [x] **T-047**: `ai/code_reviewer.py` + tool `code_review`, prompt mínimo con secretos redactados y aviso en Agent Panel; 5 tests.
- [x] **T-048**: 6 tests de regresión del loop/output y fix de `GoalTracker` (fallos persistentes hasta una tool exitosa; bugs explicados limpian el bloqueo); 6 tests.
- [x] **T-049**: `ai/backend.py` + delegación en `AIClient`, factory lazy con registro,`AI_BACKEND` y fallback; 5 tests.
- [x] **T-050**: `ai/opencode_backend.py` sobre ACP real (JSON-RPC por líneas, handshake, `cwd` absoluto, permisos y `session/update`); 6 tests.
- [x] **T-051**: selector `AI_BACKEND`, evento `AI_BACKEND_CHANGED`, reconstrucción de clientes y fallback a LiteLLM; 4 tests.
- [x] **T-052**: `ai/opencode_catalog.py` + ventana de selección, merge global/bundle/workspace, prefijo `/skill`, recarga por mtime; 6 tests.
- [x] **T-053**: auto-inyección de 1-2 skills relevantes en prompts ACP, `AI_SKILLS_AUTO`, aviso `OPENCODE_SKILLS_AUTO`; 5 tests.
- [x] **T-054**: `ai/acp_session.py` con colas por sesión, `OpenCodeBackend` serializa prompts por `sessionId` sin cola global; 4 tests.
- [x] **T-055**: `ai/model_catalog.py` con catálogo local de LiteLLM, listado vivo por proveedor, fallback y `GROQ_API_KEY`; 6 tests.
- [x] **T-056**: 6 tests de contrato e integración de backends, catálogos y `AIClient`; consistencia de `stream_chat_completion` en OpenCode; 6 tests.

## Descartadas

- [x] **T-019**: marketplace remoto — descartada por T-H105 (instalación local únicamente).
- [x] **T-040**: `browser_action` con Playwright — descartada por T-H104 (sólo `search_web` + `read_url_content`).
- T-014 y T-015 fueron descartadas en Fase 2 — ver `.tasks/TASKS_FASE2.md`.
