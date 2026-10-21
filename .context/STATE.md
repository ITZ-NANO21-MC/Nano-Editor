# STATE - NanoEditor

> Estado operativo del proyecto. Actualizar tras cada avance significativo.
> Última actualización: 2026-10-21

## 📍 Estado Actual

- **Fase activa:** Fase 3 — Extensibilidad, Snippets, Testing e IA (**planificada**: 56 tareas = 48 IA + 8 humanas, en 4 partes de 12)
- **Módulo en curso:** ninguno — fase planificada, pendiente de arranque (Parte 1 = cierre UX del debugger + runner de tests)
- **Versión del proyecto:** v4.0 (Modular Edition)
- **Rama Git actual:** `main`
- **Bloqueos:** 8 tareas IA bloqueadas por decisiones humanas (T-H102, T-H103, T-H104, T-H105, T-H107, T-H108); las 40 restantes pueden ejecutarse ya.

## 🐛 Bugs conocidos (de `Docs/bug_errores_refactorizacion.md`) — v4.0.1

| # | Bug | Severidad | Estado |
| :--- | :--- | :--- | :--- |
| 1 | Crash X11 `X_CreatePixmap` | 🔴 Crítica | ✅ Corregido (T-001) |
| 2 | Agente alucina (fallos de tool call) | 🔴 Alta | ✅ Corregido (T-002) |
| 3 | Doble registro de `terminal_run` | 🟠 Media | ✅ Corregido (T-003) |
| 4 | `grep`/tools devuelven salida vacía | 🟠 Media | ✅ Corregido (T-004) |
| 5 | CWD desincronizado con el workspace | 🟠 Media | ✅ Corregido (T-005) |
| 6 | `replace_file_content` altera indentación | 🟠 Media | ✅ Corregido (T-006) |

**Nota:** bug #1 validado en entorno con display (T-H002) — 4 tests bajo X11 virtual (`tests/test_ui_smoke.py`).

## ✅ Última Acción

- **Acción:** cierre de la Fase 2 y **planificación de la Fase 3** (56 tareas: 48 IA + 8 humanas) → `.tasks/TASKS.md`.
- **Decisión T-H001:** el debugger de Fase 2 soporta **sólo Python**; T-014 (DAP/JS) y T-015 (GDB/LSP) quedan **fuera de alcance** y ya no bloquean el trabajo de IA.
- **T-H002 (bug #1 en X11):** validado automáticamente bajo X11 virtual con `tests/test_ui_smoke.py` (4 tests). Xvfb no está instalado en el sistema; se usó un binario extraído sin root en `/tmp/opencode`.
- **T-H003 (UX del panel):** checklist en `.tasks/DEBUGGER_UX_CHECKLIST.md` + validación automatizada `tests/test_debug_panel_ui.py` (7 tests). Mejoras aplicadas: resaltado real de la línea en pausa, recarga de `launch.json` al cambiar de workspace, marcado del frame activo, parser de call stack compatible con traceback, desuscripción del `EventBus` al destruir el panel.
- **Fase 2 archivada:** `.tasks/TASKS_FASE2.md`. Los 8 pendientes UX del checklist se han formalizado como T-001…T-010 (Módulo A de la Fase 3).
- **Documentación:** 6 documentos obsoletos de `Docs/` eliminados (comparativa, roadmap de paridad, plan de migración, análisis de proyecto, README del AI Assistant, CHANGELOG) e índices de `README.md` y `.context/ROADMAP.md` actualizados.

## ⏭️ Siguiente Acción

1. Resolver **T-H101** (orden/prioridad de los módulos) para arrancar la Parte 1.
2. Ejecutar `/task-run --until-blocked` con la Parte 1 (T-001…T-010, T-028, T-029).
3. Resolver en paralelo T-H102, T-H103, T-H107 (desbloquean 4 tareas de la Parte 4).

## 🧪 Estado de Tests

- **Marcos:** pytest (18 archivos de test en `tests/`).
- **Verificación local (dev-env):** `188 passed, 0 failed` (sin `DISPLAY`; los 11 tests de UI se saltan). Con X11 virtual: `tests/test_debug_panel_ui.py` + `tests/test_ui_smoke.py` = 11 passed.
- **Commit de referencia del baseline:** `f33713f` (Fase 2 commiteada en `a78b4ae`).

## 📝 Notas

- El proyecto ya tenía documentación extensa en `Docs/` (antes `Informacion/`); se conserva como referencia histórica.
- Los `.bak` y `legacy/` no forman parte del código activo.
- **Variables de entorno:** solo 7 son leídas por el código (ver ADR-003). El proveedor Groq ya funciona vía LiteLLM, pero falta exponer `GROQ_API_KEY` en `ai/client.py` (tarea pendiente).

**Tareas generadas para la fase actual**: 56 tareas (48 IA, 8 Humano) en 4 partes de 12 → ver `.tasks/TASKS.md`
**Tareas IA**: 48 pendientes · 0 completadas · 8 bloqueadas (T-018, T-019, T-026, T-037, T-040, T-041, T-046, T-047) · 40 ejecutables
**Tareas humanas**: 8 pendientes (T-H101 … T-H108 — ver `.tasks/HUMAN_TASKS.md`); 1 imprescindible (T-H101), 7 bloquean tareas concretas.
**Fase 2** (cerrada): 18 tareas (15 IA, 3 Humano) → ver `.tasks/TASKS_FASE2.md`
