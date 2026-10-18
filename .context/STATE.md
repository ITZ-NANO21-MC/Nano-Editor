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

- **Acción:** Limpieza documental y de configuración.
- **Resultado:** `Informacion/` → `Docs/` (26 docs purgados), READMEs (raíz, `legacy/`, `tests/`) actualizados al estado real, y `.env.example` reducido a las **7 variables realmente usadas** (ver ADR-003). Commits `a9c3bd0`, `407c157`, `005939d`, `bc7fa1c` pusheados a `origin/main`.

## ⏭️ Siguiente Acción

1. Revisar y ajustar `CONTEXT.md` y `ROADMAP.md`.
2. Ejecutar `/plan-phase --phase 1` para planificar el siguiente módulo de la Fase 2
   (o iniciar Fase 3 si se prioriza extensibilidad).

## 🧪 Estado de Tests

- **Marcos:** pytest (15 archivos de test en `tests/`).
- **Documentación previa reporta:** 76 tests, 100% passed.
- **Verificación local pendiente:** ejecutar `./scripts/run_tests.sh` para confirmar cobertura actual.

## 📝 Notas

- El proyecto ya tenía documentación extensa en `Docs/` (antes `Informacion/`); se conserva como referencia histórica.
- Los `.bak` y `legacy/` no forman parte del código activo.
- **Variables de entorno:** solo 7 son leídas por el código (ver ADR-003). El proveedor Groq ya funciona vía LiteLLM, pero falta exponer `GROQ_API_KEY` en `ai/client.py` (tarea pendiente).

**Tareas**: Ver `.tasks/TASKS.md` para el detalle de tareas IA/Humano.
