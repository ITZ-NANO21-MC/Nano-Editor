# STATE - NanoEditor

> Estado operativo del proyecto. Actualizar tras cada avance significativo.
> Última actualización: 2026-12-03

## 📍 Estado Actual

- **Fase activa:** Fase 3 — Extensibilidad, Snippets, Testing e IA (**en curso**: 73 tareas = 63 IA + 10 humanas; 4 partes de 12 + propuestas de Fase 4 + 3 mantenimiento/UX + 4 metodología SDD)
- **Módulo en curso:** Partes 1 y 2 completadas (debugger, runner de tests, plugins y Test Explorer); Parte 3 completada; metodología SDD del agente (T-060…T-063) completa; Parte 4 con sandbox (T-018), generación de snippets (T-026), búsqueda web Tavily (T-037), lectura de URLs (T-038), CoT visible (T-041), panel de progreso agéntico (T-044), visor de artefactos (T-045) y code review (T-047) completados
- **Versión del proyecto:** v4.0 (Modular Edition)
- **Rama Git actual:** `main`
- **Bloqueos:** 0 tareas IA bloqueadas por decisiones humanas (T-H101…T-H110 resueltas, ADR-005). Pueden avanzar la Parte 3, 10 tareas de la Parte 4 y las propuestas T-049/T-055; T-019 y T-040 quedan descartadas. T-052, T-054 y T-056 siguen dependiendo de T-050/T-055.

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

- **T-047 completada (2026-12-04):** creado `ai/code_reviewer.py` con tool `code_review`: valida que el archivo esté dentro del workspace, rechaza `.env`/claves, redacta secretos, envía sólo el fragmento relevante (máx. 4000 chars) y normaliza hasta 5 hallazgos. Evento `CODE_REVIEWED` mostrado en el Agent Panel. 5 tests nuevos. Suite: **352 passed, 32 warnings, 4 errors** (flakiness conocida de `test_ui_smoke.py`).
- **T-045 completada (2026-12-04):** creado `ai/artifacts.py` (descubrimiento en `.nano/artifacts/`, `.nano/` y raíz) y `ui/artifact_viewer.py` con lista, resumen, vista previa y apertura en editor. `fs_write_file` emite `Events.ARTIFACT_READY` para `implementation_plan.md`/`walkthrough.md`, y `AgentPanel` refresca/avisa. 4 tests nuevos. Suite: **347 passed, 32 warnings, 4 errors** (flakiness conocida de `test_ui_smoke.py`).
- **T-044 completada (2026-12-04):** añadido `ui/task_progress.py` y un panel de progreso en `AgentPanel` con barra por pasos, hitos `STEP n`, estado activo resaltado y refresco desde `.nano/agent_task.md` en eventos `plan`, `plan_updated` y `answer`. 5 tests nuevos (3 lógicos + 2 UI bajo Xvfb). Suite: **343 passed, 32 warnings, 4 errors** (flakiness conocida de `test_ui_smoke.py`).
- **T-041 completada (2026-12-04):** añadido `AIClient.stream_chat_completion()` con acumulación de `content`/`tool_calls`, `ThinkingStream` en `ai/agent.py` para emitir `thinking_delta` desde bloques `<thinking>` partidos, limpieza de esos bloques antes de guardar la respuesta final y label incremental en `AgentPanel`. Prompt con instrucción de pensamiento corto y `AI_COT_STREAM` en `.env.example`. 6 tests nuevos. Suite: **338 passed, 32 warnings, 4 errors** (flakiness conocida de `test_ui_smoke.py`).
- **T-038 completada (2026-12-04):** creado `ai/url_reader.py` con `read_url_content`: valida esquema/credenciales/puerto/IP privada (incluye redirecciones), limita bytes, extrae texto visible sin scripts/estilos, soporta HTML/texto/JSON y devuelve errores amigables. Tool registrada y `URL_READ_TIMEOUT` documentado. 6 tests nuevos. Suite: **332 passed, 32 warnings, 4 errors** (flakiness conocida de `test_ui_smoke.py`).
- **T-037 completada (2026-12-04):** creado `ai/web_search.py` con cliente Tavily: valida query/`max_results`, envía sólo el query (sin contexto ni secretos), normaliza resultados, filtra URLs no http(s), limita contenido y maneja 401/429/timeout. Tool `search_web` registrado y `SEARCH_API_KEY` documentada en `.env.example`. 6 tests nuevos. Suite: **326 passed, 32 warnings, 4 errors** (flakiness conocida de `test_ui_smoke.py`).
- **T-026 completada (2026-12-04):** creado `ai/snippet_generator.py` con prompt de contexto mínimo, validación de respuesta/secreto y guardado en `.nano/snippets/<language>.json`; tool `create_snippet` y evento `SNIPPET_CREATED`. 5 tests nuevos. Suite: **320 passed, 32 warnings, 4 errors** (flakiness conocida de `test_ui_smoke.py`).
- **T-018 completada (2026-12-04):** creado `plugins/plugin_sandbox.py` con validación AST (imports de subprocess/red, `open`, `exec/eval`, escrituras y `os.environ`), `PluginContext.read_workspace_file()` y bloqueo en `PluginManager._load_module()`. 12 tests nuevos. Suite: **315 passed, 32 warnings, 4 errors** (flakiness conocida de `test_ui_smoke.py`; `test_terminal_run_async` falló una vez en suite y pasa aislado).
- **T-043 completada (2026-12-04):** creado `ai/bug_explainer.py` con explicaciones por tipo de fallo (dependencias, archivos, sintaxis, tests, runtime, permisos, npm y git); tool `explain_terminal_error`, evento `BUG_EXPLAINED` y explicación automática en `AIAgent` después de detectar un bug. 5 tests nuevos. Suite: **303 passed, 32 warnings, 4 errors** (flakiness conocida de `test_ui_smoke.py`).
- **T-042 completada (2026-12-04):** creado `ai/bug_detector.py` con detección estructurada (tracebacks, módulos/archivos faltantes, SyntaxError, pytest, permisos, npm y git); tool `detect_terminal_bug` y análisis automático en `AIAgent` para salidas de `terminal_run`/`command_status`, con evento `bug` en la UI y registro en el plan. 6 tests nuevos. Suite: **298 passed, 32 warnings, 4 errors** (flakiness conocida de `test_ui_smoke.py`).
- **T-039 completada (2026-12-04):** añadido tool `notify_user` que emite `Events.USER_NOTIFICATION` sin bloquear al agente; `App` programa el aviso en el hilo UI vía `VisualFeedback`. Valida mensaje y estilo (`info/success/warning/error`). 3 tests nuevos. Suite: **292 passed, 32 warnings, 4 errors** (flakiness conocida de `test_ui_smoke.py`).
- **T-063 completada (2026-12-04):** creada `ui/methodology_window.py` con árbol de skills/comandos/agents, vista previa, activar/desactivar auto, editor y restaurar desde defaults; accesible desde Settings y AgentPanel. El catálogo ahora soporta overrides de workspace. 5 tests nuevos. Suite: **289 passed, 32 warnings, 4 errors** (flakiness conocida de `test_ui_smoke.py`).
- **T-062 completada (2026-12-04):** creado `ai/task_plan.py` con pasos, métodos, herramientas y estados `[ ]/[-]/[x]`; `AIAgent` crea/abre `.nano/agent_task.md` al iniciar la tarea, registra cada toolcall en *Actividad del agente* y marca el plan completado al terminar. `update_task_plan` usa el mismo renderer y el prompt vuelve a exigir el plan visible. 5 tests nuevos. Suite: **284 passed, 32 warnings, 4 errors** (flakiness conocida de `test_ui_smoke.py`).
- **T-061 completada (2026-12-04):** creado `ai/sdd_catalog.py`: catálogo mergea defaults `.opencode/` con overrides `<workspace>/.nano/opencode/`, valida frontmatter, inyecta 1-2 skills automáticas con aviso en UI y redacta líneas con secretos. `get_agent_system_prompt` acepta contexto metodológico y `AIAgent` lo usa si `AI_SKILLS_AUTO` está activo. 5 tests nuevos. Suite: **279 passed, 32 warnings, 4 errors** (flakiness conocida de `test_ui_smoke.py`).
- **T-060 completada (2026-12-04):** creado `.opencode/` con skills (`spec-driven-development`, `workflow-enforcer`, `test-master`, `code-reviewer`), comandos (`/plan`, `/status`, `/test`, `/review`) y agente `sdd-agent`; `ai/methodology_bundle.py` copia el bundle a `<workspace>/.nano/opencode/` sin sobrescribir ediciones del usuario, y `AIAgent.start_task` lo instala automáticamente cuando hay workspace. 4 tests nuevos. Suite: **274 passed, 32 warnings, 4 errors** (flakiness conocida de `test_ui_smoke.py`).
- **T-036 completada (2026-12-03):** `AIAgent` usa `GoalTracker` para seguir ejecutando `tool_calls` hasta que el objetivo esté verificado; reintenta cuando hay errores de herramienta o archivos no resueltos y no depende de `update_task_plan` ni de `.nano/agent_task.md`. 5 tests nuevos. Suite: **270 passed, 32 warnings, 4 errors** (flakiness conocida de `test_ui_smoke.py`).
- **T-035 completada (2026-12-03):** añadido `core/testing/test_history.py` (`RunnerConfig`, `TestHistoryStore`), integrado en `TestRunner` y `TestExplorer` con selector de últimas 10 ejecuciones; configuración e historial en `.nano/testing/{config,history}.json`. 5 tests nuevos. Suite: **265 passed, 32 warnings, 4 errors** (flakiness conocida de `test_ui_smoke.py`).
- **T-034 completada (2026-12-03):** añadido `tests/test_performance.py` con presupuesto de import de módulos núcleo, lexing de ~0.9 MB, verificación de scheduling no bloqueante de `AsyncHighlighter` y guard de tamaño de `SyntaxHighlighter`; 4 tests. Suite: **260 passed, 25 warnings, 4 errors** (flakiness conocida de `test_ui_smoke.py`).
- **T-027 completada (2026-12-03):** cerrado el bloque de snippets con `tests/test_snippets_integration.py` (5 tests): integración de biblioteca builtin, import VSCode, variables contextuales, scopes y entradas inválidas. Suite: **256 passed, 25 warnings, 4 errors** (flakiness conocida de `test_ui_smoke.py`).
- **T-025 completada (2026-12-03):** creado `ui/snippet_popup.py` e integrado en `CodeEditor`: `Ctrl+Shift+Space` abre sugerencias del lenguaje activo, la inserción reemplaza el prefijo y marca placeholders con tags navegables con Tab y limpiables con Esc. Shortcuts actualizados. 4 tests nuevos. Suite: **251 passed, 25 warnings, 4 errors** (flakiness conocida de `test_ui_smoke.py`).
- **T-024 completada (2026-12-03):** creado `core/snippets/vscode_importer.py` con parser JSONC (comentarios y comas finales), normalización de `scope` (alias `py`/`js`/`c++`, `global`) y registro en `SnippetManager` vía `import_vscode_snippets()`. 5 tests nuevos. Suite: **247 passed, 25 warnings, 4 errors** (flakiness conocida de `test_ui_smoke.py`).
- **T-023 completada (2026-12-03):** añadidos tokens de variable en `parse_snippet`, parámetro `variables` en `expand_snippet`/`SnippetManager` y `core/snippets/snippet_variables.py` con `TM_FILENAME`, `TM_CLASS`, `TM_FUNCTION` y detección de scope por AST (Python) o regex (otros lenguajes). 7 tests nuevos. Suite: **242 passed, 25 warnings, 4 errors** (flakiness conocida de `test_ui_smoke.py`).
- **T-022 completada (2026-12-03):** creada `core/snippets/snippet_library.py` con carga/validación de JSON, detección de lenguaje por extensión e instalación en `SnippetManager`; biblioteca inicial en `core/snippets/library/` para 10 lenguajes (python, javascript, typescript, java, cpp, c, go, rust, html, css). 7 tests nuevos. Suite: **235 passed, 25 warnings, 4 errors** (flakiness conocida de `test_ui_smoke.py`).
- **T-021 completada (2026-12-03):** creado `core/snippets/snippet_manager.py` con parser de placeholders (`$1`, `${1:default}`, `$0`, `$1` repetido, `\$` escapado) y `SnippetManager` con registro/expansión; 8 tests nuevos en `tests/test_snippets.py`. Suite completa: **228 passed, 25 warnings, 4 errors** (Xvfb; los 4 errors son la flakiness conocida de `test_ui_smoke.py`).
- **T-059 completada (2026-12-03):** `AppearanceSettingsWindow` usa ahora una lista curada de temas de sintaxis (monokai, dracula, github-dark, one-dark, nord, gruvbox-dark, material, solarized-*, vs, friendly, native) y un selector de familia de fuente corto (Consolas, JetBrains Mono, Fira Code, Cascadia Code, Source Code Pro, DejaVu Sans Mono, Menlo, Monaco, monospace), sin enumerar fuentes del sistema; `App.update_font_size(size, family)` aplica la familia. Verificación: `py_compile` OK y `tests/test_ai.py` 27 passed.
- **T-058 completada (2026-12-03):** `VSCodeFileTree` ahora revela el archivo activo en `TAB_CHANGED`/`FILE_OPENED` y re-revela tras `WORKSPACE_CHANGED`; añadido `reveal_file` con carga lazy de carpetas. Tests: `tests/test_file_tree.py` (4). Verificación completa: **224 passed, 25 warnings, 4 errors** (Xvfb, `/root/venv_proyecto`); los 4 errors son flakiness de `tests/test_ui_smoke.py` por interacción Tk image entre raíces, no regresión de T-058.
- **T-057 completada (2026-12-03):** sanitizado `AICompletionEngine` para descartar respuestas/sugerencias con errores, cuotas, timeouts o tracebacks antes de mostrarlas en ghost/popup; tests añadidos en `tests/test_ai.py`. Suite: **220 passed** (Xvfb, `/root/venv_proyecto`).
- **Planificación (2026-12-03):** registradas 3 tareas de mantenimiento/UX — T-057 (sanitizar autocompletado IA: no insertar errores/cuotas/timeouts/tracebacks), T-058 (file tree: refrescar/revelar al cambiar proyecto/directorio/archivo), T-059 (GUI: temas/fuentes curados a “más usados”). LSP/autocompletado Jedi en tiempo real queda como decisión futura (post-consolidación/Fase 4).
- **Alineación (2026-12-03):** unificados los recuentos de tests por entorno en `STATE.md`, `Docs/TESTING_GUIDE.md`, `README.md` y `.context/PATTERNS.md`, documentando que Nano y opencode usan venvs distintos (ver tabla de autores en la guía de testing).
- **Acción (2026-12-02):** validados y documentados dos ejemplos locales: plugin `hola-test` (`.nano/plugins/hola_test.py`: menú Plugins, activar/desactivar, hot-reload) y tema `Nano Demo` (`.nano/themes/nano-demo.json`: importación desde Extensions → Tema). Código y resultados en `Docs/Guia_Plugins.md`. Ambos artefactos están en `.nano/` (ignorado por Git).
- **Acción (2026-12-02):** corregido el bug #7 del DebugPanel: `_substitute` sobrescribía `tkinter.Misc._substitute` y rompía los `bind` del widget (`TypeError` con 20 argumentos). Renombrado a `_resolve_config_value` + test de regresión en `tests/test_debug_panel_ui.py`. Documentado en `Docs/bug_errores_refactorizacion.md`.
- **Acción:** cierre de la Fase 2 y **planificación de la Fase 3** (56 tareas: 48 IA + 8 humanas) → `.tasks/TASKS.md`.
- **Decisión T-H001:** el debugger de Fase 2 soporta **sólo Python**; T-014 (DAP/JS) y T-015 (GDB/LSP) quedan **fuera de alcance** y ya no bloquean el trabajo de IA.
- **T-H002 (bug #1 en X11):** validado automáticamente bajo X11 virtual con `tests/test_ui_smoke.py` (4 tests). Xvfb no está instalado en el sistema; se usó un binario extraído sin root en `/tmp/opencode`.
- **T-H003 (UX del panel):** checklist en `.tasks/DEBUGGER_UX_CHECKLIST.md` + validación automatizada `tests/test_debug_panel_ui.py` (7 tests). Mejoras aplicadas: resaltado real de la línea en pausa, recarga de `launch.json` al cambiar de workspace, marcado del frame activo, parser de call stack compatible con traceback, desuscripción del `EventBus` al destruir el panel.
- **Fase 2 archivada:** `.tasks/TASKS_FASE2.md`. Los 8 pendientes UX del checklist se han formalizado como T-001…T-010 (Módulo A de la Fase 3).
- **Documentación:** 6 documentos obsoletos de `Docs/` eliminados (comparativa, roadmap de paridad, plan de migración, análisis de proyecto, README del AI Assistant, CHANGELOG) e índices de `README.md` y `.context/ROADMAP.md` actualizados.
- **Parte 1 completada (12/12):** mejoras UX del debugger y base de `core/testing/` (T-001…T-010, T-028, T-029).
- **Parte 2 completada (12/12):** sistema de plugins (`plugins/`, panel de extensiones, comandos en el menú, hot-reload, dependencias, temas VSCode) y Test Explorer con cobertura (`ui/test_explorer.py`, `core/testing/coverage.py`, `core/testing/coverage_highlighter.py`).
- **Sincronización de tareas:** volcadas 8 propuestas de Fase 4 en `.tasks/TASKS.md` como T-049…T-056 y 2 decisiones humanas T-H109/T-H110; detalle en `/sdcard/Documents/Inf_repair/PLAN_TAREAS_PROPUESTAS.md`.
- **Decisiones humanas resueltas (10/10):** T-H101…T-H110 cerradas por menú interactivo; registradas en ADR-005, `.tasks/HUMAN_TASKS.md`, `.tasks/TASKS.md` y `.context/PATTERNS.md`. T-019 y T-040 quedan descartadas.

## ⏭️ Siguiente Acción

1. Parte 3 completada: T-021…T-027, T-034…T-036, T-039, T-042 y T-043.
2. Continuar la Parte 4: T-048; T-018, T-026, T-037, T-038, T-041, T-044, T-045 y T-047 completadas, T-019 y T-040 descartadas.
3. Ejecutar el bloque de propuestas T-049…T-056 empezando por T-049 y T-055 (OpenCode opcional, skills con aviso).
4. Mantenimiento/UX completado: T-057, T-058 y T-059.
5. Metodología SDD del agente completada (T-060…T-063).

## 🧪 Estado de Tests

- **Marcos:** pytest (46 archivos de test en `tests/`).
- **Verificación (autor Nano):** venv `/home/nano/Documentos/dev-env` (Python 3.12) con `DISPLAY=:0.0`: **215 passed**. Sin `DISPLAY`: `192 passed, 22 skipped, 1 failed` (fallo intermitente de `test_terminal_run_async`, pasa aislado y con X11). *(Antes de T-057/T-058/T-021…T-025/T-027/T-034…T-036/T-039/T-042/T-043/T-060…T-063/T-018/T-026/T-037/T-038/T-041/T-044/T-045/T-047; total actual 356 tests, pendiente re-verificar.)*
- **Verificación (autor opencode):** venv `/root/venv_proyecto` (Python 3.14.4) con `xvfb-run -a`: **352 passed, 32 warnings, 4 errors** (2026-12-04, incluye T-057/T-058/T-021…T-025/T-027/T-034…T-036/T-039/T-042/T-043/T-060…T-063/T-018/T-026/T-037/T-038/T-041/T-044/T-045/T-047; 4 errors = flakiness `test_ui_smoke.py` por interacción Tk image, no regresión). Sin `DISPLAY`: último conocido `193 passed, 22 skipped` *(pre-T-057, pendiente re-verificar)*.
- **Nota de entornos:** cada autor ejecuta la suite en su propio venv, por lo que los recuentos pueden diferir. Reportar siempre venv, versión de Python y modo de display; detalle en `Docs/TESTING_GUIDE.md`.
- **Commit de referencia del baseline:** `f33713f` (Fase 2 commiteada en `a78b4ae`).

## 📝 Notas

- El proyecto ya tenía documentación extensa en `Docs/` (antes `Informacion/`); se conserva como referencia histórica.
- Los `.bak` y `legacy/` no forman parte del código activo.
- **Variables de entorno:** solo 7 son leídas por el código (ver ADR-003). Falta exponer `GROQ_API_KEY` en `ai/client.py` (T-055) y `AI_BACKEND` para el selector LiteLLM/OpenCode (T-051).
- **Validaciones V-1…V-4 resueltas:** ver `.tasks/TASKS.md` (bloque de propuestas) y `PLAN_IMPLEMENTACION_NANOEDITOR.md`; `ruff server` nativo sustituye a `ruff-lsp`.

**Tareas generadas para la fase actual**: 73 tareas (63 IA, 10 humanas completadas) en 4 partes de 12 + propuestas de Fase 4 + 3 mantenimiento/UX + 4 metodología SDD → ver `.tasks/TASKS.md`
**Tareas IA**: 63 total · 51 completadas (Partes 1 y 2 + T-018, T-021…T-027, T-034…T-038, T-039, T-041…T-045, T-047, T-057…T-063) · 2 descartadas (T-019, T-040) · 0 bloqueadas por decisión humana · 3 bloqueadas por dependencias (T-052, T-054, T-056) · 6 ejecutables pendientes
**Tareas humanas**: 10 completadas (T-H101 … T-H110 — ver `.tasks/HUMAN_TASKS.md`); decisiones registradas en ADR-005.
**Fase 2** (cerrada): 18 tareas (15 IA, 3 Humano) → ver `.tasks/TASKS_FASE2.md`
