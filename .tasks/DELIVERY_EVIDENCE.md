# Dossier de entrega — 2026-12-16 (sesión y workspace por proyecto)

- **ID:** T-120 (un solo `session.json` por proyecto + `workspace.json`; riesgo MEDIO por cambiar el arranque).
- **Archivos:** `core/session_manager.py`, `core/editor_view.py`, `ui/file_tree.py`, `tests/test_session.py`, `tests/test_startup_workspace.py`, `Docs/specs/2026-12-16-session-workspace-layout.md`, artefactos SDD.
- **Qué:** la raíz del proyecto es `folders[0]` (sin `.nano/.nano`); arranque restaura el último workspace antes de crear paneles y sin caer en `os.getcwd()`; `save_session()` escribe también `.nano/workspace.json` y el puntero global; sin workspace el árbol queda vacío.
- **Verificación:** 19 tests de sesión/workspace/arranque headless + 13 UI en verde; auditoría `delivery-guard` LISTO; suite completa `571 passed, 1 failed` (único fallo: `test_large_file_lexing_budget`).
- **Riesgos:** se restauró `~/.nano-editor/last_workspace.json` (estaba contaminado por tests con `/tmp`) y se hizo `autouse` el aislamiento; los 5 `session.json` de Arquitectura_patrones están respaldados en `.nano/_backup-sessions-2026-12-16/`.
- **Siguiente:** ola 2 — T-091 → T-093 → T-096 → T-092 → T-098 (cadena secuencial desbloqueante).
- **Rollback:** revertir el commit de T-120; para deshacer la migración de datos, restaurar los archivos del backup y el `.bak-2026-12-16` del puntero global.
