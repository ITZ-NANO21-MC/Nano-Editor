# Dossier de entrega — 2026-12-20 (ola 6: editor + enrutamiento IA)

- **ID:** T-121…T-127 · riesgo BAJO tras corregir la auditoría de la ola (`delivery-guard` en ronda final).
- **Archivos:** `core/cursor.py`, `core/indent_guides.py`, `core/text_area.py`, `core/text_edit_commands.py`, `core/tab_manager.py`, `core/session_manager.py`, `ai/client.py`, `ai/assistant.py`, `ai/completion.py`, `ai/snippet_generator.py`, `ui/sidebar.py`, 6 test files nuevos, spec `2026-12-18-editor-ux-and-ai-routing.md` y artefactos SDD.
- **Qué:** el scroll sigue al cursor tras Enter; `Ctrl+Z` ya no borra contenido cargado ni restaura otra pestaña; Backspace recorre niveles de indentación; guías verticales sin tocar el texto; backend/modelo por función se aplican al cambiarlos; el autocompletado descarta errores de LiteLLM y nunca le pasa un modelo `opencode/`; `session.json` guarda fuente y backends/modelos por rol.
- **Verificación:** 88 tests dirigidos + 31 de regresión tras la auditoría (todos en verde); suite completa `605 passed, 1 failed` (único fallo: `test_large_file_lexing_budget`).
- **Riesgos corregidos:** el evento `AI_BACKEND_CHANGED` ya no anula el override por rol; `snippet_generator` importa `config` para su fallback; las guías solo se refrescan en la ventana visible y conservan el resto del archivo. Resta el fallo preexistente `test_large_file_lexing_budget`.
- **Siguiente:** ola 2 original — T-091 → T-093 → T-096 → T-092 → T-098 (cadena secuencial desbloqueante).
- **Rollback:** revertir el commit de la ola 6; los cambios son de código, sin migración de datos (la sesión anterior sigue siendo legible, solo no contiene los campos nuevos).

ID: T-093 · riesgo: BAJO · veredicto: LISTO
Archivos: core/editor_view.py, core/tab_manager.py, core/text_area.py, tests/test_editor_external_reload.py
Qué: detección en segundo plano de archivos modificados externamente; recarga automática de buffers limpios preservando cursor/scroll y aviso único sin sobrescribir buffers sucios o archivos ausentes/ilegibles.
Verificación: dirigida 35 passed (17 nuevos en tests/test_editor_external_reload.py) con Python 3.12.3 y DISPLAY=:0; suite completa 626 passed / 2 failed (test_large_file_lexing_budget preexistente y test_old_runner_events_are_ignored_after_workspace_changed intermitente, pasa aislado y en 22 passed combinados); ruff acotado, compileall, bandit -q -ll y git diff --check limpios.
Riesgos: 5 hallazgos BAJO no bloqueantes documentados por delivery-guard: redraw de números de línea al reemplazar en pestaña Untitled (core/tab_manager.py:431); FocusIn de widget hijo puede posponer la comprobación al poll de 2 s (core/editor_view.py:474); si falla Thread.start/after queda un borde de inflight/resultado viejo (core/editor_view.py:522); _tab_has_unsaved_changes es fail-open ante TclError (core/editor_view.py:566); el poll puede reprogramarse si _closing ya es True (core/editor_view.py:479).
Siguiente: T-096 — Layout: reconfigurar pesos del grid al ocultar/mostrar terminal, panel IA y árbol para expandir el editor.
Rollback: git revert d84e885
