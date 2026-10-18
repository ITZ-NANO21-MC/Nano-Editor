# STATE - NanoEditor

> Estado operativo del proyecto. Actualizar tras cada avance significativo.
> Última actualización: 2026-10-18

## 📍 Estado Actual

- **Fase activa:** Fase 2 — Características IDE (parcial)
- **Módulo en curso:** `core/debugger/` (pendiente: variable inspector, call stack viewer, debugger JS)
- **Versión del proyecto:** v4.0 (Modular Edition)
- **Rama Git actual:** `main`
- **Bloqueos:** 6 bugs activos (ver abajo)

## 🐛 Bugs conocidos (de `Docs/bug_errores_refactorizacion.md`) — v4.0.1

| # | Bug | Severidad |
| :--- | :--- | :--- |
| 1 | Crash X11 `X_CreatePixmap` | 🔴 Crítica |
| 2 | Agente alucina (fallos de tool call) | 🔴 Alta |
| 3 | Doble registro de `terminal_run` | 🟠 Media |
| 4 | `grep`/tools devuelven salida vacía | 🟠 Media |
| 5 | CWD desincronizado con el workspace | 🟠 Media |
| 6 | `replace_file_content` altera indentación | 🟠 Media |

**Acción prioritaria:** resolver bugs #1 y #2 antes de avanzar de fase.

## ✅ Última Acción

- **Acción:** Plan de tareas de la Fase 2 (`/task-plan --phase 2`).
- **Resultado:** 18 tareas generadas (15 IA, 3 Humano) en `.tasks/`; 2 tareas IA bloqueadas por la decisión humana T-H001.

## ⏭️ Siguiente Acción

1. Completar las tareas humanas de `.tasks/HUMAN_TASKS.md` (empezando por T-H001, que desbloquea T-014/T-015).
2. Ejecutar `/task-run --until-blocked` para iniciar las tareas de IA de la Fase 2.

## 🧪 Estado de Tests

- **Marcos:** pytest (15 archivos de test en `tests/`).
- **Documentación previa reporta:** 76 tests, 100% passed.
- **Verificación local pendiente:** ejecutar `./scripts/run_tests.sh` para confirmar cobertura actual.

## 📝 Notas

- El proyecto ya tenía documentación extensa en `Docs/` (antes `Informacion/`); se conserva como referencia histórica.
- Los `.bak` y `legacy/` no forman parte del código activo.
- **Variables de entorno:** solo 7 son leídas por el código (ver ADR-003). El proveedor Groq ya funciona vía LiteLLM, pero falta exponer `GROQ_API_KEY` en `ai/client.py` (tarea pendiente).

**Tareas generadas para la fase actual**: 18 tareas (15 IA, 3 Humano) → ver `.tasks/TASKS.md`
**Tareas humanas pendientes**: 3 (ver `.tasks/HUMAN_TASKS.md`) · 2 tareas IA bloqueadas por humano (T-014, T-015).
