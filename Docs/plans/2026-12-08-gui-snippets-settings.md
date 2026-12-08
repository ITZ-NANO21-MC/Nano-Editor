# GUI de snippets e importación VSCode Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Arreglar el teclado del popup de snippets, permitir importar `code-snippets` de VSCode desde la GUI con persistencia, y hacer Settings visible en el menú.

**Architecture:** El popup recibe callbacks y enlaza las teclas en su propio Listbox; la importación reutiliza `install_vscode_snippets()` y `save_snippet()` desde un helper en `ai/snippet_generator.py`; `CodeEditor` carga `.nano/snippets/` al iniciar y `ExtensionsPanel` ofrece el botón; Settings se añade al menú View.

**Tech Stack:** Python 3.11+, tkinter/customtkinter, pytest.

**Spec:** `Docs/specs/2026-12-08-gui-snippets-settings-design.md`

## Global Constraints

- Tests de UI con `pytestmark = pytest.mark.skipif(not os.environ.get("DISPLAY"), ...)`; verificar con `DISPLAY=:0.0`.
- Convención de commits: Conventional Commits (`fix(snippets)`, `feat(snippets)`, `docs`, ...).
- No modificar los artefactos locales de `.nano/` del usuario (`plugins`, `themes`, `session`).
- Los snippets de usuario viven en `.nano/snippets/<lenguaje>.json` con el formato `{ "language", "snippets": { prefix: {body, description} } }`.
- `TabManager` tiene **una sola** instancia de `CodeEditor` (`self.text_area`): no hace falta recargar varios editores.

## Review Focus

- Foco en el Listbox del popup: `<Return>` debe insertar y cerrar; `<Escape>` debe cerrar sin insertar y devolver el foco — test en Task 1.
- `<Up>/<Down>` con el popup abierto deben mover la selección sin escribir en el editor — test en Task 1.
- JSONC de VSCode con comentarios/comas finales debe importar y persistir en `.nano/snippets/` — test en Task 2 (ampliando `tests/test_vscode_importer.py`, que ya cubre el parser).
- Un `.json` inválido dentro de `.nano/snippets/` no debe romper el arranque del editor — test en Task 2.
- El usuario debe poder abrir Settings desde `View` sin conocer `Ctrl+,` — test en Task 3.

---

### Task 1: Teclado del popup de snippets

**Files:**
- Modify: `ui/snippet_popup.py` (`__init__`, `show`, nuevos handlers)
- Modify: `core/text_area.py:393-425` (`show_snippet_completions`)
- Test: `tests/test_snippet_popup.py`

**Interfaces:**
- Consumes: `SnippetPopup(master, text_widget, snippets)`; `CodeEditor._insert_snippet(snippet)`; `CodeEditor._on_completion_select(event)` existente.
- Produces: `SnippetPopup(master, text_widget, snippets, on_select=None, on_cancel=None)`; `CodeEditor._on_snippet_selected(snippet: Snippet) -> None`; `CodeEditor._on_snippet_cancelled() -> None`.

- [ ] **Step 1: Write the failing tests**

Añadir a `tests/test_snippet_popup.py`:

```python
def test_enter_on_popup_listbox_inserts_snippet(editor_env):
    editor, root = editor_env
    editor.insert("1.0", "fo")
    editor.mark_set("insert", "1.2")
    editor.show_snippet_completions()
    root.update()
    popup = editor.snippet_popup
    _select_prefix(popup, "for")
    popup.listbox.event_generate("<Return>")
    root.update()
    assert editor.get("1.0", "end-1c").startswith("for item in items:")
    assert editor.snippet_popup is None


def test_escape_on_popup_listbox_closes_without_inserting(editor_env):
    editor, root = editor_env
    editor.insert("1.0", "fo")
    editor.mark_set("insert", "1.2")
    editor.show_snippet_completions()
    root.update()
    popup = editor.snippet_popup
    assert root.focus_get() is popup.listbox
    popup.listbox.event_generate("<Escape>")
    root.update()
    assert editor.snippet_popup is None
    assert editor.get("1.0", "end-1c") == "fo"


def test_arrow_keys_move_selection_without_editing(editor_env):
    editor, root = editor_env
    editor.insert("1.0", "fo")
    editor.mark_set("insert", "1.2")
    editor.show_snippet_completions()
    root.update()
    popup = editor.snippet_popup
    before = popup.listbox.curselection()[0]
    popup.listbox.event_generate("<Down>")
    root.update()
    assert popup.listbox.curselection()[0] != before
    assert editor.get("1.0", "end-1c") == "fo"
```

Extraer `_select_prefix(popup, prefix)` como helper local del archivo (selecciona la primera entrada que empieza por `prefix`).

- [ ] **Step 2: Run tests to verify they fail**

Run: `DISPLAY=:0.0 /home/nano/Documentos/dev-env/bin/python3 -m pytest tests/test_snippet_popup.py -q -p no:cacheprovider`
Expected: FAIL — los eventos sobre el Listbox no insertan ni cierran.

- [ ] **Step 3: Implement the popup bindings**

En `ui/snippet_popup.py`: aceptar `on_select`/`on_cancel` en `__init__`; enlazar en `self.listbox`: `<Return>` y `<Tab>` → `confirm_selection()` y `on_select(snippet)`; `<Escape>` → `hide()` y `on_cancel()`; `<Up>/<Down>` → `move_selection(-1/+1)`. Cada handler devuelve `"break"`.

En `core/text_area.py`: pasar `on_select=self._on_snippet_selected` y `on_cancel=self._on_snippet_cancelled` al construir `SnippetPopup`; implementar ambos métodos para limpiar `self.snippet_popup`, insertar si aplica y `self.focus_set()`. Conservar `_on_completion_select` / `_on_completion_hide` tal cual para las llamadas directas existentes.

- [ ] **Step 4: Run tests to verify they pass**

Run: el comando del Step 2.
Expected: `7 passed` (los 4 tests existentes + 3 nuevos).

- [ ] **Step 5: Commit**

```bash
git add ui/snippet_popup.py core/text_area.py tests/test_snippet_popup.py
git commit -m "fix(snippets): handle Enter and Escape inside snippet popup"
```

### Task 2: Carga e importación persistente de snippets de usuario

**Files:**
- Create: `ai/snippet_import.py`
- Modify: `core/snippets/snippet_manager.py` (método `load_user_snippets`)
- Modify: `core/text_area.py` (`__init__`)
- Test: `tests/test_snippet_import.py`

**Interfaces:**
- Consumes: `SnippetManager.register/get/all/load_library`; `install_vscode_snippets(manager, path) -> int`; `save_snippet(snippet, workspace_root) -> Path`.
- Produces: `SnippetManager.load_user_snippets(workspace_root: str) -> int`; `install_vscode_snippets_from_file(path: str, workspace_root: str, manager: SnippetManager) -> int` en `ai/snippet_import.py`.

- [ ] **Step 1: Write the failing tests**

```python
def test_load_user_snippets_reads_workspace_library(tmp_path):
    lib = tmp_path / ".nano" / "snippets"
    lib.mkdir(parents=True)
    (lib / "python.json").write_text(
        '{"language":"python","snippets":{"myfor":{"body":"for x in y:\\n    $0"}}}',
        encoding="utf-8",
    )
    manager = SnippetManager()
    assert manager.load_user_snippets(str(tmp_path)) == 1
    assert manager.get("myfor", "python") is not None


def test_load_user_snippets_ignores_invalid_file(tmp_path):
    lib = tmp_path / ".nano" / "snippets"
    lib.mkdir(parents=True)
    (lib / "python.json").write_text("{ invalid json", encoding="utf-8")
    assert SnippetManager().load_user_snippets(str(tmp_path)) == 0


def test_import_from_vscode_persists_snippets(tmp_path):
    source = tmp_path / "code-snippets"
    source.write_text(
        '{\n  // snippet de ejemplo\n'
        '  "Py For":{"prefix":"pyfor","body":"for ${1:i} in ${2:xs}:\\n    $0",'
        '"scope":"python"},\n}',
        encoding="utf-8",
    )
    manager = SnippetManager()
    count = install_vscode_snippets_from_file(str(source), str(tmp_path), manager)
    assert count == 1
    assert manager.get("pyfor", "python") is not None
    assert (tmp_path / ".nano" / "snippets" / "python.json").exists()
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `/home/nano/Documentos/dev-env/bin/python3 -m pytest tests/test_snippet_import.py -q -p no:cacheprovider`
Expected: FAIL — `load_user_snippets` e `install_vscode_snippets_from_file` no existen.

- [ ] **Step 3: Implement `load_user_snippets`**

En `core/snippets/snippet_manager.py`: `def load_user_snippets(self, workspace_root: str) -> int`, iterar `.nano/snippets/*.json`, llamar `self.load_library(path)`, ignorar `OSError`/`ValueError`/`JSONDecodeError` por archivo y devolver el total.

En `core/text_area.py`: añadir `import os` y, tras `self.snippet_manager.load_builtin()`, llamar `self.snippet_manager.load_user_snippets(os.getcwd())`.

- [ ] **Step 4: Implement `install_vscode_snippets_from_file`**

Crear `ai/snippet_import.py`: snapshot de `{(s.language, s.prefix) for s in manager.all()}`, llamar `install_vscode_snippets(manager, path)`, guardar con `save_snippet(s, workspace_root)` cada snippet nuevo y devolver el count devuelto por el importador. Usar `str(path)` y `str(workspace_root)`.

- [ ] **Step 5: Run tests to verify they pass**

Run: el comando del Step 2, más `pytest tests/test_vscode_importer.py tests/test_snippets_integration.py -q`.
Expected: todos PASS.

- [ ] **Step 6: Commit**

```bash
git add ai/snippet_import.py core/snippets/snippet_manager.py core/text_area.py tests/test_snippet_import.py
git commit -m "feat(snippets): load and persist user snippet libraries"
```

### Task 3: Botón de importación y entrada Settings

**Files:**
- Modify: `core/editor_view.py` (`import_vscode_snippets`)
- Modify: `ui/extensions_panel.py` (botón en el header)
- Modify: `ui/menu_bar.py` (menú View)
- Test: `tests/test_ui_smoke.py`

**Interfaces:**
- Consumes: `install_vscode_snippets_from_file(path, workspace_root, manager) -> int`; `App.show_settings`; `App.feedback.show_success/show_error`.
- Produces: `App.import_vscode_snippets() -> None`; `ExtensionsPanel.import_snippets() -> None`.

- [ ] **Step 1: Write the failing tests**

Añadir a `tests/test_ui_smoke.py` (usa el fixture `app` existente y este helper local):

```python
def _labels(widget):
    found = []
    for child in widget.winfo_children():
        try:
            value = child.cget("text")
            if value:
                found.append(str(value))
        except Exception:
            pass
        found.extend(_labels(child))
    return found


def test_settings_entry_exists_in_view_menu(app):
    labels = []
    for button, items in app.menu_bar.menu_buttons.items():
        if button.cget("text") == "View":
            labels = [label for label, _ in items]
    assert any("Settings" in label for label in labels)


def test_extensions_panel_has_snippet_import_button(app):
    texts = _labels(app.extensions_panel)  # helper local ya existente en el módulo
    assert any("Importar snippets" in text for text in texts)
    assert callable(getattr(app, "import_vscode_snippets", None))
```

Nota: no reutilizar el `_labels` de `tests/test_debug_panel_ui.py`; definirlo aquí como se muestra.

- [ ] **Step 2: Run tests to verify they fail**

Run: `DISPLAY=:0.0 /home/nano/Documentos/dev-env/bin/python3 -m pytest tests/test_ui_smoke.py -q -p no:cacheprovider`
Expected: FAIL en los dos tests nuevos.

- [ ] **Step 3: Implement the GUI wiring**

En `core/editor_view.py`: `def import_vscode_snippets(self) -> None` — `filedialog.askopenfilename(title="Importar snippets de VSCode", filetypes=[("JSON","*.json *.code-snippets")])`; si hay path, `root = self.workspace_manager.folders[0] if ... else os.getcwd()`, `count = install_vscode_snippets_from_file(path, root, self.tab_manager.text_area.snippet_manager)`, y `self.feedback.show_success(f"{count} snippets importados")` (o `show_error` con el mensaje de excepción).

En `ui/extensions_panel.py`: botón `Importar snippets` en el header, `command=self.import_snippets`; el método delega en `self.app.import_vscode_snippets()`.

En `ui/menu_bar.py`: añadir `("Settings... (Ctrl+,)", app.show_settings)` al menú View.

- [ ] **Step 4: Run tests to verify they pass**

Run: el comando del Step 2.
Expected: los 2 tests nuevos PASS; los existentes sin regresiones nuevas (la flakiness conocida de `test_ui_smoke.py` se reporta si aparece).

- [ ] **Step 5: Commit**

```bash
git add core/editor_view.py ui/extensions_panel.py ui/menu_bar.py tests/test_ui_smoke.py
git commit -m "feat(ui): import VSCode snippets and expose Settings in View menu"
```

### Task 4: Documentación y cierre

**Files:**
- Modify: `README.md`
- Modify: `.context/STATE.md`
- Commit: `Docs/specs/2026-12-08-gui-snippets-settings-design.md`, `Docs/plans/2026-12-08-gui-snippets-settings.md`

- [ ] **Step 1: Update documentation**

En `README.md`: sección corta de Snippets con `Ctrl+Shift+Space`, botón *Extensions → Importar snippets*, persistencia en `.nano/snippets/`, y nota de que Escape/Enter funcionan con el popup. En `.context/STATE.md`: nueva entrada en "Última Acción".

- [ ] **Step 2: Verify full suite**

Run: `DISPLAY=:0.0 /home/nano/Documentos/dev-env/bin/python3 -m pytest -q -p no:cacheprovider`
Expected: todos los tests pasan salvo la flakiness documentada de `test_ui_smoke.py`.

- [ ] **Step 3: Commit and push**

```bash
git add README.md .context/STATE.md Docs/specs/2026-12-08-gui-snippets-settings-design.md Docs/plans/2026-12-08-gui-snippets-settings.md
git commit -m "docs(snippets): document popup keys, VSCode import and Settings entry"
git push origin main
```
