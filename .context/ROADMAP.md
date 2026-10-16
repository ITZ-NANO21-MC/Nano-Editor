# ROADMAP - NanoEditor

> Plan de fases derivado del estado real del proyecto (v4.0), de `Docs/ROADMAP_V4.md`,
> `Docs/PLAN_MIGRACION_AGENTE.md`, `Docs/Lista_Tools_Funcionalidades_Agente.md`,
> `Docs/Guia_*.md`, `Docs/Estrategia_Optimizacion_Futura.md` y `Docs/bug_errores_refactorizacion.md`.
> Última actualización: 2026-10-15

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

### 🟡 Fase 2: Características IDE — PARCIAL

**Completado:**
- Debug Python (pdb) + consola · Git completo · Refactoring · Workspace · Navegación

**Pendiente:**
- `core/debugger/` — Variable inspector (TreeView), Call stack viewer, JavaScript debugger (DAP), GDB/otros lenguajes
- Configuraciones de launch (`launch.json`)
- **🐛 Bugs activos** (de `Docs/bug_errores_refactorizacion.md`):
  - Crash X11 `X_CreatePixmap` (crítico)
  - Agente alucina (fallos de tool call)
  - Doble registro de `terminal_run`
  - `grep`/tools silenciosos (no devuelven salida)
  - CWD desincronizado con el workspace
  - `replace_file_content` altera indentación

**Dependencias:** Fase 1.

### ⬜ Fase 3: Extensibilidad, Snippets, Testing e IA — PENDIENTE

**Extensibilidad (plugins):**
- `plugins/plugin_manager.py`, `plugins/plugin_api.py` — PluginManager + API + hot-reload + gestión de dependencias
- Marketplace de extensiones · Sandboxing de plugins · Panel UI "Extensions"
- Temas de terceros (import `.json` de VSCode)

**Snippets:**
- `core/snippets/snippet_manager.py` — Motor + biblioteca por lenguaje + variables (`$1`) + import VSCode + generación con IA

**Testing:**
- `core/testing/test_runner.py` + `ui/test_explorer.py` — Discovery, runner, coverage
- Visualización de cobertura · Tests de integración/E2E/performance

**IA / Agente:**
- Bucle de ejecución de `tool_calls` (`Docs/PLAN_MIGRACION_AGENTE.md`, único pendiente del plan)
- Tools: `search_web`, `read_url_content`, `browser_action` (Playwright), `notify_user`
- Bucle CoT explícito ("Thinking") · Auto-Bug Detection · Explicación dinámica de errores de terminal
- Panel de Progreso Agéntico (Task Boundaries) · Visor de Artefactos (`implementation_plan.md`, `walkthrough.md`)
- Ghost text mid-line · Cache de respuestas frecuentes · Code review automático

**Dependencias:** Fase 2.

### ⬜ Fase 4: Colaboración, QA, Seguridad, Performance y Release — PENDIENTE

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
