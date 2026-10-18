# STATE - NanoEditor

> Estado operativo del proyecto. Actualizar tras cada avance significativo.
> Última actualización: 2026-10-18

## 📍 Estado Actual

- **Fase activa:** Fase 2 — Características IDE (parcial)
- **Módulo en curso:** todos los módulos de Fase 2 completados; sólo restan tareas bloqueadas (debugger multi-lenguaje T-014/T-015) y validación humana.
- **Versión del proyecto:** v4.0 (Modular Edition)
- **Rama Git actual:** `main`
- **Bloqueos:** 2 tareas IA bloqueadas por decisión humana (T-H001) — ver `.tasks/TASKS.md`.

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

- **Acción:** `/task-run --until-blocked` — completados los 6 bug fixes **T-001 … T-006** (tras las tareas de debugger T-007 … T-013).
- **Resultado:** guard de iconos `core/icon_utils.py` (bug #1); guard anti-alucinación en `ai/agent.py` + prompt (bug #2); test de regresión de registro único (bug #3); `grep_search` tolerante a binarios/ilegibles (bug #4); sincronización CWD terminal↔`ToolRegistry` vía `event_bus` (bug #5); `replace_file_content` con fallback tolerante a indentación (bug #6). Nuevos tests en `test_agent_guard.py`, `test_ai_tools.py`, `test_workspace.py`, `test_ai.py`.

## ⏭️ Siguiente Acción

1. Tareas humanas: **T-H001** (decide alcance debugger multi-lenguaje → desbloquea T-014/T-015), T-H002 (validar bug #1 en X11), T-H003 (UX del panel debugger).
2. Tras T-H001, retomar `/task-run --until-blocked` con T-014/T-015.

## 🧪 Estado de Tests

- **Marcos:** pytest (16 archivos de test en `tests/`).
- **Verificación local (dev-env):** `176 passed, 0 failed` (los 2 fallos pre-existentes quedaron resueltos por T-003 y T-005).
- **Commit de referencia del baseline:** `f33713f` (cambios de esta sesión sin commitear).

## 📝 Notas

- El proyecto ya tenía documentación extensa en `Docs/` (antes `Informacion/`); se conserva como referencia histórica.
- Los `.bak` y `legacy/` no forman parte del código activo.
- **Variables de entorno:** solo 7 son leídas por el código (ver ADR-003). El proveedor Groq ya funciona vía LiteLLM, pero falta exponer `GROQ_API_KEY` en `ai/client.py` (tarea pendiente).

**Tareas generadas para la fase actual**: 18 tareas (15 IA, 3 Humano) → ver `.tasks/TASKS.md`
**Tareas IA completadas**: 13 (T-001 … T-013) · **pendientes**: 0 · **bloqueadas**: 2 (T-014, T-015)
**Tareas humanas pendientes**: 3 (T-H001, T-H002, T-H003 — ver `.tasks/HUMAN_TASKS.md`).
