# Dossier de entrega — 2026-12-20 (ola 6: editor + enrutamiento IA)

- **ID:** T-121…T-127 · riesgo BAJO tras corregir la auditoría de la ola (`delivery-guard` en ronda final).
- **Archivos:** `core/cursor.py`, `core/indent_guides.py`, `core/text_area.py`, `core/text_edit_commands.py`, `core/tab_manager.py`, `core/session_manager.py`, `ai/client.py`, `ai/assistant.py`, `ai/completion.py`, `ai/snippet_generator.py`, `ui/sidebar.py`, 6 test files nuevos, spec `2026-12-18-editor-ux-and-ai-routing.md` y artefactos SDD.
- **Qué:** el scroll sigue al cursor tras Enter; `Ctrl+Z` ya no borra contenido cargado ni restaura otra pestaña; Backspace recorre niveles de indentación; guías verticales sin tocar el texto; backend/modelo por función se aplican al cambiarlos; el autocompletado descarta errores de LiteLLM y nunca le pasa un modelo `opencode/`; `session.json` guarda fuente y backends/modelos por rol.
- **Verificación:** 88 tests dirigidos + 31 de regresión tras la auditoría (todos en verde); suite completa `605 passed, 1 failed` (único fallo: `test_large_file_lexing_budget`).
- **Riesgos corregidos:** el evento `AI_BACKEND_CHANGED` ya no anula el override por rol; `snippet_generator` importa `config` para su fallback; las guías solo se refrescan en la ventana visible y conservan el resto del archivo. Resta el fallo preexistente `test_large_file_lexing_budget`.
- **Siguiente:** ola 2 original — T-091 → T-093 → T-096 → T-092 → T-098 (cadena secuencial desbloqueante).
- **Rollback:** revertir el commit de la ola 6; los cambios son de código, sin migración de datos (la sesión anterior sigue siendo legible, solo no contiene los campos nuevos).
