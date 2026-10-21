# TAREAS DEL PROYECTO - NanoEditor (Fase 2) — ARCHIVO

> Fase 2 **CERRADA** (2026-10-21). 18 tareas: 15 IA (13 completadas, 2 descartadas) + 3 humanas (completadas).
> Baseline de código: `f33713f`. Commits: `a78b4ae`, `05b67c4`, `004b4b8`, `9e3d325`.
> El plan vigente está en `.tasks/TASKS.md` (Fase 3).

| ID | Tarea | Dueño | Estado | Depende de | Bloquea a | Modelo sugerido |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| T-001 | Fix bug #1 crash X11 `X_CreatePixmap` 🔴 | IA | ✅ Completada | - | - | big-pickle |
| T-002 | Fix bug #2 agente alucina (tool calls) 🔴 | IA | ✅ Completada | - | - | big-pickle |
| T-003 | Fix bug #3 doble registro `terminal_run` | IA | ✅ Completada | - | - | deepseek-v4.1-flash |
| T-004 | Fix bug #4 `grep`/tools devuelven salida vacía | IA | ✅ Completada | - | - | deepseek-v4.1-flash |
| T-005 | Fix bug #5 CWD desincronizado con el workspace | IA | ✅ Completada | - | - | deepseek-v4.1-flash |
| T-006 | Fix bug #6 `replace_file_content` altera indentación | IA | ✅ Completada | - | - | deepseek-v4.1-flash |
| T-007 | Variable inspector — modelo en `core/debugger/` | IA | ✅ Completada | - | T-008, T-013 | deepseek-v4.1-flash |
| T-008 | Variable inspector — UI en `ui/debug_panel.py` | IA | ✅ Completada | T-007 | - | space-bunny |
| T-009 | Call stack viewer — modelo en `core/debugger/` | IA | ✅ Completada | - | T-010, T-013 | deepseek-v4.1-flash |
| T-010 | Call stack viewer — UI en `ui/debug_panel.py` | IA | ✅ Completada | T-009 | - | space-bunny |
| T-011 | `launch.json` — esquema + loader en `core/debugger/` | IA | ✅ Completada | - | T-012, T-013 | deepseek-v4.1-flash |
| T-012 | `launch.json` — UI de selección de configuraciones | IA | ✅ Completada | T-011 | - | space-bunny |
| T-013 | Tests de debugger (variables, call stack, launch) | IA | ✅ Completada | T-007, T-009, T-011 | - | deepseek-v4.1-flash |
| T-014 | Adaptador DAP (JavaScript) | IA | ❌ Fuera de alcance (T-H001) | T-H001 | - | - |
| T-015 | Adaptador GDB / otros lenguajes | IA | ❌ Fuera de alcance (T-H001) | T-H001 | - | - |
| T-H001 | Decidir alcance/prioridad del debugger multi-lenguaje (DAP vs GDB/LSP) | Humano | ✅ Completada | - | T-014, T-015 | - |
| T-H002 | Validar fix de bug #1 en entorno con display (X11) | Humano | ✅ Completada | - | - | - |
| T-H003 | Revisión/validación UX del panel de debugger | Humano | ✅ Completada | - | - | - |

## Pendientes UX heredados → formalizados en Fase 3

Los 8 ítems de "Pendiente (humano)" de `.tasks/DEBUGGER_UX_CHECKLIST.md` se han convertido en tareas formales
T-001 … T-009 (IA) + T-010 (tests) del Módulo A de la Fase 3. Ver `.tasks/TASKS.md`.
