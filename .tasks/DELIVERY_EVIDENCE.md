# Dossier de entrega — 2026-12-16

- **ID:** T-115 + T-116 + T-117 (correcciones de UI; riesgo BAJO; `delivery-guard` LISTO).
- **Archivos:** `core/text_area.py`, `ui/menu_bar.py`, `tests/test_snippet_popup_keyrelease.py`, `tests/test_menu_bar_dismiss.py`, `.tasks/TASKS.md`, `.context/STATE.md`, `Docs/archive/state-history.md`.
- **Qué:** el `KeyRelease` de Ctrl(+Shift)+Space ya no re-filtra con prefijo vacío y cierra el popup de snippets; los desplegables de la barra superior se cierran con clic fuera o Esc (incluso con popup del editor activo), con destrucción diferida y sin fugas de bindings/widgets; el clic real sobre un botón entrega el canvas interno de `CTkButton` y la guarda por ascendencia evita cerrar el menú recién abierto.
- **Verificación:** 21 tests dirigidos en verde; GUI real con eventos Tk (press/release, clic fuera, Esc desde root y desde editor); auditoría `delivery-guard` LISTO; suite completa `530 passed, 3 failed`.
- **Riesgos:** `test_large_file_lexing_budget` (presupuesto de performance preexistente), `test_extensions_header_buttons_stay_usable` (depende del `.nano/session.json` local) y `test_backend_uses_per_session_queue` (flake de orden/hilos; pasa aislado). Ninguno relacionado con UI.
- **Siguiente:** ola 2 — T-091 → T-093 → T-096 → T-092 → T-098 (cadena secuencial desbloqueante).
- **Rollback:** revertir `3def29a` y `cf7932f`; no hay cambios de configuración global ni de datos.
