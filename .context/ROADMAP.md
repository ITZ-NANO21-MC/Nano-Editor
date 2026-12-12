# ROADMAP - NanoEditor

> Plan de fases derivado del estado real del proyecto (v4.0), de
> `Docs/Lista_Tools_Funcionalidades_Agente.md`, `Docs/Guia_*.md`,
> `Docs/Estrategia_Optimizacion_Futura.md` y `Docs/bug_errores_refactorizacion.md`.
> Última actualización: 2026-12-12

## 🎯 Objetivo del Proyecto

Consolidar NanoEditor como un IDE ligero y profesional: rendimiento, extensibilidad (plugins),
colaboración, características nivel IDE (debugging, refactoring) y estabilidad (tests, CI/CD).

## 📅 Fases

### ✅ Fase 0: Adopción SDD — COMPLETADA (2026-10-15)
Generación de archivos de contexto (`.context/`) y roles (`.prompts/`).

### ✅ Fase 1: Fundamentos y Arquitectura Modular — COMPLETADA
- `event_bus.py` — Event-Driven Architecture (pub/sub)
- `core/editor_view.py`, `core/text_area.py`, `core/tab_manager.py` — Núcleo del editor
- `core/syntax_highlighter.py`, `core/async_highlighter.py` — Resaltado asíncrono
- `core/file_handler.py` — Operaciones de disco y backups
- Reestructuración modular por clusters (`core`, `ai`, `ui`, `terminal`, `navigation`)
- Eliminación de dependencias circulares + imports absolutos

**Dependencias:** ninguna (base).

### ✅ Fase 2: Características IDE — COMPLETADA (2026-10-21)
- Debug Python (pdb) + consola · Git completo · Refactoring · Workspace · Navegación
- `core/debugger/` — Variable inspector, Call stack viewer y `launch.json` (T-007 … T-013)
- **🐛 Bugs corregidos** (de `Docs/bug_errores_refactorizacion.md`): crash X11 `X_CreatePixmap`, agente alucina, doble registro de `terminal_run`, `grep` silencioso, CWD desincronizado y `replace_file_content` (T-001 … T-006)
- Decisión T-H001: debugger **sólo Python** (DAP/JS y GDB/LSP fuera de alcance)

**Dependencias:** Fase 1.

### ✅ Fase 3: Extensibilidad, Snippets, Testing e IA — COMPLETADA (núcleo; cierres pendientes planificados)

> Estado 2026-12-12: las 4 partes, propuestas de Fase 4, mantenimiento/UX y metodología SDD están cerradas; ADR-006 quedó implementada (T-064…T-074). Quedan 19 tareas de cierre priorizadas (ver sección «Cierres posteriores a Fase 3»).

**Plan de tareas:** 102 tareas (92 numeradas + 10 humanas completadas) en **4 partes** de 12 tareas + propuestas de Fase 4 + 3 mantenimiento/UX + 4 metodología SDD + ADR-006 + cierres T-075/T-076 y T-087…T-102 → ver `.tasks/TASKS.md`, `.tasks/AI_TASKS.md`, `.tasks/HUMAN_TASKS.md`. De las numeradas: 71 hechas, 2 descartadas, 19 pendientes.
- **Parte 1** (T-001…T-010, T-028, T-029): cierre UX del debugger + base del runner de tests — **✅ completada (12/12)**
- **Parte 2** (T-011…T-017, T-020, T-030…T-033): extensibilidad (plugins) + Test Explorer y cobertura — **✅ completada (12/12)**
- **Parte 3** (T-021…T-025, T-027, T-034…T-036, T-039, T-042, T-043): snippets + performance + bucle del agente
- **Parte 4** (T-018, T-019, T-026, T-037, T-038, T-040, T-041, T-044…T-048): features avanzadas de IA y plugins — decisiones resueltas; T-019 y T-040 descartadas
- **Propuestas de Fase 4** (T-049…T-056, decisiones T-H109/T-H110 resueltas): backend OpenCode opcional (LiteLLM por defecto), skills/comandos con aviso, catálogo de modelos, serialización ACP y carga lazy. Ver `PLAN_TAREAS_PROPUESTAS.md` y ADR-005.
- **Mantenimiento/UX** (T-057…T-059, registradas 2026-12-03): sanitizar autocompletado IA (no insertar errores/cuotas/timeouts/tracebacks), refrescar/revelar file tree al cambiar proyecto/directorio/archivo, y limitar temas/fuentes de la GUI a una lista curada de “más usados”. **LSP/autocompletado Jedi en tiempo real**: T-101 (adaptador LSP opcional) y T-100 (proveedor estático por lenguaje) quedaron planificados en 2026-12-12 como cierres de Fase 3; no son requisito para entrar en Fase 4.
- **Metodología SDD para el agente** (T-060…T-063, registradas 2026-12-04): bundle `.opencode/` editable por workspace, catálogo con inyección de 1-2 skills, plan visible `.nano/agent_task.md` actualizado tras cada acción y UI de edición.

**Extensibilidad (plugins)** — Onda 2
- `plugins/plugin_manager.py`, `plugins/plugin_api.py` — PluginManager + API + hot-reload + gestión de dependencias
- Instalación local (sin marketplace) · Sandboxing de sólo lectura (T-018) · Panel UI "Extensions"
- Temas de terceros (import `.json` de VSCode)

**Snippets** — Onda 2
- `core/snippets/snippet_manager.py` — Motor + biblioteca por lenguaje + variables (`$1`) + import VSCode + generación con IA

**Testing** — Onda 3
- `core/testing/test_runner.py` + `ui/test_explorer.py` — Discovery, runner, coverage
- Visualización de cobertura · Tests de integración/E2E/performance

**IA / Agente** — Onda 3
- Bucle de ejecución de `tool_calls` (ejecuta las tools hasta completar el objetivo sin depender de un plan externo)
- Tools: `search_web`, `read_url_content`, `browser_action` (Playwright), `notify_user`
- Bucle CoT explícito ("Thinking") · Auto-Bug Detection · Explicación dinámica de errores de terminal
- Panel de Progreso Agéntico (Task Boundaries) · Visor de Artefactos (`implementation_plan.md`, `walkthrough.md`)
- Ghost text mid-line · Cache de respuestas frecuentes · Code review automático

**Cierre UX del debugger (heredado de Fase 2)** — Onda 1
- Reload de `launch.json`, "Run" con la config seleccionada, ruta completa en breakpoints, scope locals/globals, watch expressions, valores largos, argumentos por frame, comandos pdb manuales, `CTkImage` para HiDPI

**Dependencias:** Fase 2.

### 🔵 Cierres posteriores a Fase 3 — PLANIFICADOS (2026-12-12)

19 tareas pendientes, organizadas en cadenas con dependencias explícitas (ver `Docs/plans/2026-12-12-priority-sequence.md` y `.tasks/TASKS.md`):

- **P0 (cadena secuencial desbloqueante):** T-099 (reemplazo de prefijo, evita `claclass`) → T-094 (auditoría de atajos, `Ctrl+L`) → T-095 (autocompletado en hilo + Esc/Tab) → T-102 (filtrado estilo VS Code) → T-100 (proveedor de keywords por lenguaje) → T-091 (Test Explorer por workspace) → T-093 (recarga externa segura) → T-096 (layout expansible) → T-092 (file tree: acciones y watcher) → T-098 (sesión con fuente/apariencia/backends).
- **P1 (i18n):** T-087 → T-088 → T-089 → T-090.
- **P2:** T-076 → T-075 (registro del SDK opcional y MCP automático), T-097 (auto-indent), T-101 (LSP opcional) y T-046 (caché de respuestas).

### ⬜ Fase 4: Colaboración, QA, Seguridad, Performance y Release — PENDIENTE

**Antes de Fase 4:** completar las cadenas P0/P1/P2 anteriores. Las propuestas T-049…T-056 y ADR-006 (T-064…T-074) ya están ejecutadas.

**Colaboración:**
- `collaboration/server.py`, `collaboration/sync_engine.py` — WebSockets + OT/CRDT
- Multi-cursor + cursores remotos · Chat de equipo · Compartir sesión con link

**Calidad / CI-CD:**
- `.github/workflows/ci.yml` — pytest, flake8, mypy, black, codecov
- Aumentar cobertura (objetivo Unit ≥ 80%) · Configurar mypy + linting

**Seguridad:**
- Rate limiting IA · Sandbox de ejecución · Cifrado de API keys (secure storage)
- Validación de contenido generado por IA · Validación de URLs · Audit logs · Permisos por operación

**Performance (post-consolidación):**
- Integrar `ripgrep` (búsqueda) · Evaluar Tree-sitter (highlight) · LSP nativo (ruff/pyright) · MyPyC/PyPy
- Baseline profiling (Scalene, py-spy) · Soporte archivos grandes (>10MB) con carga incremental
- Minimapa · Multi-cursor · Búsqueda global instantánea

**UI/UX / Accesibilidad:**
- Iconos personalizados · Animaciones · Tooltips · Shortcuts overlay
- Screen reader · High contrast · Navegación teclado · Font scaling · Color blind modes
- Terminal: multi-pestaña, temas de color, persistencia · Git: history viewer, blame, push/pull UI

**Backend dual y MCP (ADR-006, T-064…T-074):**
- Cliente de asistencia por CLI con el modelo del desplegable · catálogos completos OpenCode/LiteLLM con caché JSON · fallback ACP → CLI → SDK · servidor MCP de tools · panel IA con OpenCode interactivo · dispatcher genérico de comandos.

**Documentación y release v4.0.**

**Dependencias:** Fase 3.

## 🔗 Grafo de Dependencias

```
Fase 1 ──▶ Fase 2 ──▶ Fase 3 ──▶ Fase 4
```

## 📊 Métricas de Éxito (v4.0)

- Abrir archivo 100MB en < 2s · Startup < 1s · Highlight < 100ms
- Cobertura de tests: Unit ≥ 80% · Integration ≥ 60% · E2E ≥ 40%
- 0 vulnerabilidades críticas

## 🟢 Funcionalidades ya completadas (NO re-planificar)

Arquitectura modular + EventBus · Multi-tab · Highlighting asíncrono · Jedi (autocompletado, F12, referencias) ·
Ghost text · LiteLLM multi-modelo + streaming · Chat contextual persistente · Agente autónomo (ReAct) +
Human-in-the-loop · Tools fs/grep/run_command/update_task_plan · Debugger Python (breakpoints, stepping,
consola) · Git (status/branch/commit/diff/conflict) · Refactoring (rename, extract, move) · Terminal interactivo
(ANSI, PTY) · Workspace (explorador, sesión, tasks) · Logging centralizado · Feedback visual · Validación/sanitización.
