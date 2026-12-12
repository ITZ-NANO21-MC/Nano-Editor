# Editor UX Fixes Implementation Plan

> **Para el ejecutor:** TDD por tarea (test que falla → fix mínimo → verificación → commit).
> Diseño: `Docs/specs/2026-12-12-editor-ux-fixes-design.md`.

**Goal:** Corregir los ocho problemas de UX reportados y ampliar la sesión con fuente/apariencia/backends.

**Architecture:** Suscripciones a `WORKSPACE_CHANGED`, polling controlado por `after()`, tabla central de atajos y reconfiguración del grid; la sesión gana claves nuevas sin romper las existentes.

**Tech Stack:** Python 3.11+, customtkinter, tkinter pathlib, pytest.

## Global Constraints

- Respetar `PATTERNS.md`: UI sin lógica pesada; EventBus para desacoplar.
- Los cambios externos nunca sobrescriben un buffer con cambios sin guardar.
- Session.json solo añade claves; versiones antiguas siguen leyéndose.

## Review Focus

- `WORKSPACE_CHANGED` debe llegar a TestExplorer y FileTree.
- Ocultar un panel no debe dejar filas con peso 0 que capturen espacio.
- Recarga externa con buffer sucio: no perder trabajo del usuario.

---

### T-091: Test Explorer por workspace

**Files:** `ui/test_explorer.py`, `tests/test_test_explorer.py`

- [ ] **Step 1:** test que emite `WORKSPACE_CHANGED` con nuevo root y comprueba que `runner.root_dir` cambia y `refresh()` se llama. Expected: FAIL.
- [ ] **Step 2:** implementar `_on_workspace_changed(folders)`, suscripción y desuscripción en `destroy()`.
- [ ] **Step 3:** verificar tests.
- [ ] **Step 4:** commit `fix(tests): follow active workspace in Test Explorer`.

### T-092: File tree toolbar y watcher

**Files:** `ui/file_tree.py`, `core/file_handler.py`, `tests/test_file_tree.py`

- [ ] **Step 1:** test con directorio temporal: crear archivo/carpeta vía toolbar y detectar cambio por polling; Expected: FAIL.
- [ ] **Step 2:** añadir botones *Nuevo archivo*, *Nueva carpeta*, *Recargar*; polling 2 s con `after()`; `reveal_file()` sin fijar `current_path` como raíz.
- [ ] **Step 3:** verificar tests y UI smoke.
- [ ] **Step 4:** commit `feat(ui): add file tree actions and change watcher`.

### T-093: Recarga de archivos externos

**Files:** `core/text_area.py`, `core/file_handler.py`, `core/editor_view.py`, `tests/test_external_file_reload.py`

- [ ] **Step 1:** test con buffers limpio/sucio y mtime cambiado: limpio recarga, sucio avisa. Expected: FAIL.
- [ ] **Step 2:** implementar vigilancia de `mtime` y diálogo de recarga; cancelar al cerrar pestaña.
- [ ] **Step 3:** verificar tests.
- [ ] **Step 4:** commit `feat(editor): reload externally changed files safely`.

### T-094: Auditoría de atajos

**Files:** `config.py` o `core/shortcuts.py`, `core/text_area.py`, `core/editor_view.py`, `ui/shortcuts_window.py`, `tests/test_shortcuts.py`

- [ ] **Step 1:** test que detecta duplicados y que `Ctrl+L` solo tiene una acción. Expected: FAIL.
- [ ] **Step 2:** centralizar tabla, remapear autocompletado IA y generar Shortcuts desde la tabla.
- [ ] **Step 3:** verificar tests.
- [ ] **Step 4:** commit `fix(ui): resolve shortcut conflicts and generate help`.

### T-095: Autocompletado no bloqueante y popup

**Files:** `ai/completion.py`, `core/completion_popup.py`, `ui/ai_completion_popup.py`, `tests/test_completion_ui.py`

- [ ] **Step 1:** test con cómputo lento: la UI sigue respondiendo y Esc/Tab cierran el popup. Expected: FAIL.
- [ ] **Step 2:** mover cómputo a hilo + sondeo `after()`; bindings Esc/Tab con foco      correcto.
- [ ] **Step 3:** verificar tests.
- [ ] **Step 4:** commit `fix(completion): keep UI responsive and close popup with Esc/Tab`.

### T-096: Layout expansible

**Files:** `core/editor_view.py`, `tests/test_layout.py`

- [ ] **Step 1:** test que oculta terminal/IA/árbol y comprueba que la fila del editor toma el peso libre. Expected: FAIL.
- [ ] **Step 2:** reconfigurar `grid_rowconfigure` en los toggles.
- [ ] **Step 3:** verificar test bajo `DISPLAY`.
- [ ] **Step 4:** commit `fix(ui): expand editor when panels are hidden`.

### T-097: Auto-indent y tab width

**Files:** `core/text_area.py`, `tests/test_indent.py`

- [ ] **Step 1:** test de Enter tras `def f():` y de Tab → 4 espacios. Expected: FAIL.
- [ ] **Step 2:** implementar auto-indent y ancho de tabulación 4 con espacios.
- [ ] **Step 3:** verificar tests.
- [ ] **Step 4:** commit `feat(editor): auto-indent and four-space tabs`.

### T-098: Sesión con fuente, apariencia y backends

**Files:** `core/session_manager.py`, `ui/sidebar.py`, `core/editor_view.py`, `tests/test_session.py`

- [ ] **Step 1:** test round-trip con `font_family`, `appearance_mode`, `AI_BACKEND`, `OPENCODE_MODEL` y roles. Expected: FAIL.
- [ ] **Step 2:** añadir claves a `_collect_ui_state()` y restaurarlas en `_restore_ui_state()`; `set_appearance_mode` y `update_font_size(family)` al restaurar.
- [ ] **Step 3:** verificar tests.
- [ ] **Step 4:** commit `feat(session): persist font, appearance and backend selection`.
