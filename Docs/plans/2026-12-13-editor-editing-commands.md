# Comandos de edición y menú contextual — Plan TDD

> **Para el ejecutor:** TDD por tarea (test que falla → fix mínimo → verificación → commit).
> Diseño: `Docs/specs/2026-12-13-editor-editing-commands-design.md`.

**Goal:** dotar al editor de las operaciones repetitivas de VS Code y de un menú contextual estándar.

**Architecture:** funciones puras en `core/text_edit_commands.py`, bindings centralizados (T-094) y `ui/editor_context_menu.py` reutilizando los mismos callbacks.

**Tech Stack:** Python, customtkinter/tkinter, pytest.

## Global Constraints

- Tab/Shift+Tab no debe interferir con el popup de autocompletado (T-102).
- Ningún atajo nuevo puede duplicar uno existente en la tabla de T-094.
- Sin dependencias nuevas.

## Review Focus

- Undo/redo con buffer sucio y pestañas múltiples.
- Comentario según el lenguaje activo (`#`, `//`, `--`, `<!-- -->`).
- Menú contextual sin fugas de widgets ni grab.

---

### T-108: Comandos de edición repetitivos

**Files:** `core/text_edit_commands.py` (nuevo), `core/text_area.py`, `core/editor_view.py`, `core/shortcuts.py` (tabla de T-094), `tests/test_editor_edit_commands.py`, `tests/test_shortcuts.py`

- [ ] **Step 1:** tests de las funciones puras: duplicar línea, eliminar línea, mover arriba/abajo, copiar línea, insertar línea, alternar comentario en 4 lenguajes e indentar selección. Expected: FAIL.
- [ ] **Step 2:** implementar las funciones, habilitar `undo=True`, enlazar `Ctrl+Z`/`Ctrl+Shift+Z`/`Ctrl+Y`, `Ctrl+D`, `Ctrl+Shift+K`, `Alt+Up/Down`, `Ctrl+Shift+Up/Down`, `Ctrl+Enter`/`Ctrl+Shift+Enter`, `Ctrl+/` y `Tab`/`Shift+Tab` (solo sin popup); registrar en la tabla de T-094.
- [ ] **Step 3:** verificar `pytest tests/test_editor_edit_commands.py tests/test_shortcuts.py -q` y smoke bajo `DISPLAY=:0.0`.
- [ ] **Step 4:** commit `feat(editor): add VS Code style editing commands and undo/redo`.

### T-109: Menú contextual del editor

**Files:** `ui/editor_context_menu.py` (nuevo), `core/text_area.py`, `core/editor_view.py`, `tests/test_context_menu.py`

- [ ] **Step 1:** test con `DISPLAY`: clic derecho en el área de texto abre un menú con las entradas estándar y cada entrada invoca el callback correcto. Expected: FAIL.
- [ ] **Step 2:** implementar el menú con `<Button-3>`, posicionamiento en el clic, cierre del popup de autocompletado si está activo, desuscripción al destruir y entradas de IA/refactorización reutilizando callbacks existentes.
- [ ] **Step 3:** verificar `pytest tests/test_context_menu.py -q` y smoke bajo `DISPLAY=:0.0`.
- [ ] **Step 4:** commit `feat(ui): add editor right-click context menu`.
