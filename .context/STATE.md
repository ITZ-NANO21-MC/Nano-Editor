# STATE - NanoEditor

> Estado operativo del proyecto. Actualizar tras cada avance significativo.
> Última actualización: 2026-10-18

## 📍 Estado Actual

- **Fase activa:** Fase 2 — Características IDE (**completa**: 13 tareas IA + 3 humanas resueltas)
- **Módulo en curso:** ninguno — Fase 2 cerrada, sin tareas IA pendientes ni bloqueadas.
- **Versión del proyecto:** v4.0 (Modular Edition)
- **Rama Git actual:** `main`
- **Bloqueos:** ninguno.

## 🐛 Bugs conocidos (de `Docs/bug_errores_refactorizacion.md`) — v4.0.1

| # | Bug | Severidad | Estado |
| :--- | :--- | :--- | :--- |
| 1 | Crash X11 `X_CreatePixmap` | 🔴 Crítica | ✅ Corregido (T-001) |
| 2 | Agente alucina (fallos de tool call) | 🔴 Alta | ✅ Corregido (T-002) |
| 3 | Doble registro de `terminal_run` | 🟠 Media | ✅ Corregido (T-003) |
| 4 | `grep`/tools devuelven salida vacía | 🟠 Media | ✅ Corregido (T-004) |
| 5 | CWD desincronizado con el workspace | 🟠 Media | ✅ Corregido (T-005) |
| 6 | `replace_file_content` altera indentación | 🟠 Media | ✅ Corregido (T-006) |

**Nota:** bug #1 pendiente de validación humana en entorno con display (T-H002).

## ✅ Última Acción

- **Acción:** cierre de la Fase 2 — resueltas las 3 tareas humanas (T-H001, T-H002, T-H003).
- **Decisión T-H001:** el debugger de Fase 2 soporta **sólo Python**; T-014 (DAP/JS) y T-015 (GDB/LSP) quedan **fuera de alcance** y ya no bloquean el trabajo de IA.
- **T-H002 (bug #1 en X11):** validado automáticamente bajo X11 virtual con `tests/test_ui_smoke.py` (4 tests). Xvfb no está instalado en el sistema; se usó un binario extraído sin root en `/tmp/opencode`.
- **T-H003 (UX del panel):** checklist en `.tasks/DEBUGGER_UX_CHECKLIST.md` + validación automatizada `tests/test_debug_panel_ui.py` (7 tests). Mejoras aplicadas: resaltado real de la línea en pausa, recarga de `launch.json` al cambiar de workspace, marcado del frame activo, parser de call stack compatible con traceback, desuscripción del `EventBus` al destruir el panel.

## ⏭️ Siguiente Acción

1. Definir la Fase 3 (no hay tareas IA pendientes ni bloqueadas en Fase 2).
2. Pendientes de UX señalados en el checklist (decisión humana): selector de scope de variables, botón "Run" usando la configuración seleccionada, path completo en breakpoints, expresiones de watch, `CTkImage` para iconos HiDPI.

## 🧪 Estado de Tests

- **Marcos:** pytest (18 archivos de test en `tests/`).
- **Verificación local (dev-env):** `188 passed, 0 failed` (sin `DISPLAY`; los 11 tests de UI se saltan). Con X11 virtual: `tests/test_debug_panel_ui.py` + `tests/test_ui_smoke.py` = 11 passed.
- **Commit de referencia del baseline:** `f33713f` (Fase 2 commiteada en `a78b4ae`).

## 📝 Notas

- El proyecto ya tenía documentación extensa en `Docs/` (antes `Informacion/`); se conserva como referencia histórica.
- Los `.bak` y `legacy/` no forman parte del código activo.
- **Variables de entorno:** solo 7 son leídas por el código (ver ADR-003). El proveedor Groq ya funciona vía LiteLLM, pero falta exponer `GROQ_API_KEY` en `ai/client.py` (tarea pendiente).

**Tareas generadas para la fase actual**: 18 tareas (15 IA, 3 Humano) → ver `.tasks/TASKS.md`
**Tareas IA completadas**: 13 (T-001 … T-013) · **pendientes**: 0 · **bloqueadas**: 0 · **descartadas**: 2 (T-014, T-015)
**Tareas humanas completadas**: 3 (T-H001, T-H002, T-H003 — ver `.tasks/HUMAN_TASKS.md`).
