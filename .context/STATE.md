# STATE - NanoEditor

> Estado operativo del proyecto. Actualizar tras cada avance significativo.
> Última actualización: 2026-12-16

## 📍 Estado Actual

- **Fase activa:** Fase 3 — Extensibilidad, Snippets, Testing e IA (núcleo completado) + ADR-006 (implementada). Inventario vigente: **114 tareas = 104 numeradas + 10 humanas**; de las numeradas, **81 hechas, 2 descartadas (T-019, T-040) y 21 pendientes (T-046, T-075, T-076, T-087…T-098, T-101, T-104…T-107)**.
- **Módulo en curso:** Fase 3 y sus propuestas de Fase 4 completas: debugger/runner/plugins/Test Explorer, snippets/performance/agente, metodología SDD, sandbox, Tavily, lectura de URLs, CoT visible, progreso agéntico, artefactos, code review, regresión del loop, contrato de backends, OpenCode ACP, selector con fallback, catálogo OpenCode, auto-inyección, serialización por sesión, catálogo de modelos y tests de contrato/integración.
- **Siguiente bloque (secuencial desbloqueante, reordenado 2026-12-13):** T-099 → T-094 → T-103 → T-095 → T-102 → T-100 → T-097 → T-108 → T-109 → T-091 → T-093 → T-096 → T-092 → T-098 → T-076 → T-075 → T-104 → T-106 → T-105 → T-087 → T-088 → T-089 → T-090 → T-107 → T-101 → T-046. Ver `Docs/plans/2026-12-12-priority-sequence.md` (5 olas: base/edición, integridad, OpenCode-administra-NanoEditor, idioma, pesado/opcional). Luego Fase 4.
- **Versión del proyecto:** v4.0 (Modular Edition)
- **Rama Git actual:** `main`
- **Bloqueos:** 0 tareas bloqueadas por decisiones humanas (T-H101…T-H110 resueltas, ADR-005). ADR-006 quedó implementada (T-064…T-074). Las 19 tareas pendientes están **planificadas y priorizadas**, no bloqueadas: cadena P0 y cadenas P1/P2 (ver plan de prioridad). T-019, T-040 descartadas.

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

- **Correcciones UX (2026-12-15):** T-110 (popups Jedi/snippets mutuamente excluyentes), T-111 (scroll paginado del menú contextual), T-112 (cierre del menú con clic/Esc), T-113 (comandos de edición en `Selection`) y T-114 (esquema JSON de snippets). 13 tests nuevos en verde; auditadas y commiteadas en `bc490ce`.
- **Ola 1 completada (2026-12-14):** T-097/T-108/T-109 (`298a694`) cerradas con auto-indent, atajos de edición y menú contextual; las 9 tareas de la ola están implementadas, auditadas y commiteadas.
- **Ola 1 (2026-12-14):** T-103 (`8728d47`), T-095/T-102/T-100 (`8ddff45`) completadas y auditadas; bundle SDD sincronizado, popup no bloqueante con filtrado estilo VS Code y keywords estáticos por lenguaje.
- **Ola 1 en ejecución (2026-12-13):** T-099 completada (`62a77f8`): `_replace_current_prefix()` centralizado en Jedi/IA/snippets/ghost text, con auditoría de `delivery-guard` (LISTO tras corregir continuaciones IA y restauración del prefijo en ghost clear). T-094 completada (`a8d3d28`): tabla central `core/shortcuts.py`, `Ctrl+L` exclusivo de *Extraer variable*, IA remapeada a `Ctrl+Alt+L` y Shortcuts generado desde la tabla; auditoría LISTO.
- **Decisión de paneles (2026-12-13):** se mantienen dos superficies diferenciadas: `IA Chat` (T-104 unifica sus pestañas y añade etiquetas/puente) y `Nano-Agent` (fuera del alcance; usa `AGENT_BACKEND` y puede ejecutar con OpenCode/ACP). T-104 actualizada en `.tasks/TASKS.md` y en sus artefactos de diseño/plan.
- **Reordenación por prioridad (2026-12-13):** plan reescrito en `Docs/plans/2026-12-12-priority-sequence.md` con 5 olas y cadena de 26 tareas; dependencias y bloqueos de `.tasks/TASKS.md` y el siguiente bloque de `.context/STATE.md` actualizados. Sin implementación aún.
- **Planificación de edición (2026-12-13):** registradas T-108 (atajos de edición estilo VS Code con undo/redo y tabla central) y T-109 (menú contextual con clic derecho), con diseño en `Docs/specs/2026-12-13-editor-editing-commands-design.md` y plan TDD en `Docs/plans/2026-12-13-editor-editing-commands.md`. Sin implementación aún.
- **Planificación TUI (2026-12-13):** registradas T-106 (visor ACP estructurado con pensamiento/tools/comandos/permisos y slash commands) y T-107 (terminal PTY reutilizable para opencode y futuras TUI como agy), con diseño en `Docs/specs/2026-12-13-tui-panel-viewer-design.md` y plan TDD en `Docs/plans/2026-12-13-tui-panel-viewer.md`. Sin implementación aún.

## ⏭️ Siguiente Acción

1. **Ola 2 (integridad/workspace), cadena secuencial desbloqueante:** T-091 → T-093 → T-096 → T-092 → T-098. Regla: no iniciar la N+1 hasta que la N pase tests y esté commiteada.
2. Después: ola 3 T-076 → T-075 → T-104 → T-106 → T-105; ola 4 T-087 → T-088 → T-089 → T-090; ola 5 T-107 → T-101 → T-046.
3. Antes de declarar completado cualquier bloque, ejecutar la suite completa y reportar explícitamente los fallos conocidos.

## 🧪 Estado de Tests

- **Marcos:** pytest (**521 tests recopilados**, 2026-12-16, venv `/home/nano/Documentos/dev-env`, Python 3.12).
- **Última suite completa (2026-12-16):** **519 passed, 3 failed**. Fallos: `test_large_file_lexing_budget` (presupuesto de performance preexistente) y dos flakes de X11/hilos (`test_tab_key_accepts_suggestion`, `test_for_assistance_uses_cli_backend_with_opencode`) que pasan aislados.
- **Fallos conocidos no bloqueantes:** `test_extensions_header_buttons_stay_usable` depende del `.nano/session.json` local; `test_async_highlighter_schedules_without_blocking` es intermitente bajo carga de hilos.
- **Convención:** reportar siempre venv, versión de Python y modo de display; detalle en `Docs/TESTING_GUIDE.md`.

## 📝 Notas

- El proyecto ya tenía documentación extensa en `Docs/` (antes `Informacion/`); se conserva como referencia histórica.
- Los `.bak` y `legacy/` no forman parte del código activo.
- **Variables de entorno:** `AI_BACKEND` (T-051) y `GROQ_API_KEY`/`OLLAMA_API_BASE` (T-055) ya están expuestas y documentadas en `.env.example`.
- **Validaciones V-1…V-4 resueltas:** ver `.tasks/TASKS.md` (bloque de propuestas) y `PLAN_IMPLEMENTACION_NANOEDITOR.md`; `ruff server` nativo sustituye a `ruff-lsp`.

**Tareas generadas para la fase actual**: 114 tareas (104 numeradas + 10 humanas completadas): Fase 3, propuestas de Fase 4, mantenimiento/UX, metodología SDD, ADR-006 y los bloques T-075/T-076, T-087…T-090, T-091…T-109 → ver `.tasks/TASKS.md`
**Tareas numeradas**: 104 total · 81 completadas · 2 descartadas (T-019, T-040) · 21 pendientes (T-046, T-075, T-076, T-087…T-098, T-101, T-104…T-107) · 0 bloqueadas
**Tareas humanas**: 10 completadas (T-H101 … T-H110 — ver `.tasks/HUMAN_TASKS.md`); decisiones registradas en ADR-005.
**Fase 2** (cerrada): 18 tareas (15 IA, 3 Humano) → ver `.tasks/TASKS_FASE2.md`
