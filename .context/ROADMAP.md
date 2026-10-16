# ROADMAP - NanoEditor

> Plan de fases derivado del estado real del proyecto (v4.0) y de `Informacion/ROADMAP_V4.md`.
> Última actualización: 2026-10-15

## 🎯 Objetivo del Proyecto

Consolidar NanoEditor como un IDE ligero y profesional: rendimiento, extensibilidad (plugins),
colaboración, características nivel IDE (debugging, refactoring) y estabilidad (tests, CI/CD).

## 📅 Fases

### ✅ Fase 0: Adopción SDD — COMPLETADA (2026-10-15)
Generación de archivos de contexto (`.context/`) y roles (`.prompts/`).

### ✅ Fase 1: Fundamentos y Arquitectura Modular — COMPLETADA
**Módulos existentes:**
- `event_bus.py` — Event-Driven Architecture (pub/sub)
- `core/editor_view.py`, `core/text_area.py`, `core/tab_manager.py` — Núcleo del editor
- `core/syntax_highlighter.py`, `core/async_highlighter.py` — Resaltado asíncrono
- `core/file_handler.py` — Operaciones de disco y backups
- Reestructuración modular por clusters (`core`, `ai`, `ui`, `terminal`, `navigation`)
- Eliminación de dependencias circulares + imports absolutos

**Dependencias:** ninguna (base).

### 🟡 Fase 2: Características IDE — PARCIAL
**Completado:**
- `core/debugger/breakpoint_manager.py`, `execution_controller.py` — Debug Python (pdb) + consola
- `core/git/git_manager.py` + `ui/git_panel.py`, `ui/diff_viewer.py`, `ui/conflict_resolver.py` — Git completo
- `core/refactoring/` (extractor, mover, renamer) — Refactoring
- `core/workspace/workspace_manager.py` — Workspace multi-carpeta
- `navigation/` (goto_definition, project_context, project_search)

**Pendiente (módulos a crear/completar):**
- `core/debugger/variable_inspector.py` — Inspección de variables
- `core/debugger/call_stack_viewer.py` — Visor de call stack
- `core/debugger/js_debugger.py` — Soporte JavaScript (DAP)
- Configuraciones de launch (`launch.json`)

**Dependencias:** Fase 1.

### ⬜ Fase 3: Extensibilidad, Snippets y Testing — PENDIENTE
**Módulos a crear:**
- `plugins/plugin_manager.py`, `plugins/plugin_api.py` — Sistema de plugins + hot-reload
- `core/snippets/snippet_manager.py` — Motor de snippets + import VSCode
- `core/testing/test_runner.py` + `ui/test_explorer.py` — Integración de tests y coverage
- `ai/assistant.py` — Mejoras de chat contextual y code review/bug detection

**Dependencias:** Fase 2.

### ⬜ Fase 4: Colaboración, QA y Release — PENDIENTE
**Módulos a crear:**
- `collaboration/server.py`, `collaboration/sync_engine.py` — Edición colaborativa (WebSockets + OT/CRDT)
- `.github/workflows/ci.yml` — CI/CD (pytest, flake8, mypy, black, coverage)
- Auditoría de seguridad (`/audit-plan`) y sandboxing de plugins
- Documentación final + release v4.0

**Dependencias:** Fase 3.

## 🔗 Grafo de Dependencias

```
Fase 1 ──▶ Fase 2 ──▶ Fase 3 ──▶ Fase 4
```

## 📊 Métricas de Éxito (v4.0)

- Abrir archivo 100MB en < 2s · Startup < 1s · Highlight < 100ms
- Cobertura de tests: Unit ≥ 80% · Integration ≥ 60% · E2E ≥ 40%
- 0 vulnerabilidades críticas
