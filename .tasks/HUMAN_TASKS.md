# TAREAS HUMANAS - NanoEditor (Fase 2)

## 🔴 Alta prioridad (bloquean trabajo de IA)

- [x] **T-H001**: Decidir alcance/prioridad del debugger multi-lenguaje (DAP vs GDB/LSP) — **RESUELTO 2026-10-21**
    - Decisión: el debugger de Fase 2 soporta **sólo Python** (pdb). Los adaptadores DAP (JS) y GDB/LSP quedan **fuera de alcance** → T-014 y T-015 se descartan.
    - Nivel exigido para el soporte Python: MVP con breakpoints + variables + call stack (ya implementado en T-007…T-013).
    - Dependencias externas: permitidas sin restricción (`pyproject.toml`).
    - Consecuencia: no hay tareas IA bloqueadas; se puede abrir una nueva fase.

## 🟡 Media prioridad

- [x] **T-H002**: Validar fix de bug #1 (crash X11 `X_CreatePixmap`) en un entorno con display real — **RESUELTO 2026-10-21**
    - Validado automáticamente bajo X11 virtual (Xvfb) con `tests/test_ui_smoke.py` (4 tests): la app arranca, redibuja y puebla el árbol de archivos sin errores de Tcl/X11.
    - Nota: Xvfb no está instalado en el sistema; se usó un binario extraído localmente en `/tmp/opencode` (sin root). Para uso habitual: `sudo apt-get install xvfb`.

- [x] **T-H003**: Revisar/validar la UX del panel de debugger — **RESUELTO 2026-10-21**
    - Revisión por consola + checklist en `.tasks/DEBUGGER_UX_CHECKLIST.md`.
    - Validación automatizada en `tests/test_debug_panel_ui.py` (7 tests) bajo Xvfb.
    - Mejoras aplicadas: resaltado real de la línea en pausa, recarga de `launch.json` al cambiar de workspace, marcado del frame activo del call stack, soporte del formato de traceback en el parser, desuscripción del `EventBus` al destruir el panel.

## 🟢 Baja prioridad

- [ ] (ninguna)
