"""T-113: comandos de edición en el menú Selection de la barra superior."""
import os

import pytest

requires_display = pytest.mark.skipif(
    not os.environ.get("DISPLAY"), reason="Requiere display X11"
)

from ui.menu_bar import ModernMenuBar


class FakeApp:
    def __init__(self):
        self.calls = []

    def __getattr__(self, name):
        return lambda *args, **kwargs: self.calls.append(name)

    def edit_command(self, name):
        self.calls.append(("edit", name))

    def edit_editor_command(self, name):
        self.calls.append(("editor", name))


def _selection_items(root, app):
    bar = ModernMenuBar(root, app)
    button = next(b for b in bar.menu_buttons if b.cget("text") == "Selection")
    return bar, [item for item in bar.menu_buttons[button] if item is not None]


@requires_display
def test_selection_incluye_comandos_de_edicion():
    import tkinter as tk

    root = tk.Tk()
    root.withdraw()
    app = FakeApp()
    _, items = _selection_items(root, app)
    labels = [label for label, _ in items]

    for expected in (
        "Deshacer (Ctrl+Z)",
        "Rehacer (Ctrl+Y)",
        "Duplicar línea (Ctrl+D)",
        "Eliminar línea (Ctrl+Shift+K)",
        "Mover línea arriba (Alt+Up)",
        "Mover línea abajo (Alt+Down)",
        "Comentar / descomentar (Ctrl+/)",
        "Indentar selección",
        "Desindentar selección (Shift+Tab)",
    ):
        assert expected in labels, f"falta {expected} en Selection"

    root.destroy()


@requires_display
def test_selection_invoca_edit_command():
    import tkinter as tk

    root = tk.Tk()
    root.withdraw()
    app = FakeApp()
    _, items = _selection_items(root, app)

    commands = dict(items)
    commands["Deshacer (Ctrl+Z)"]()
    commands["Duplicar línea (Ctrl+D)"]()
    commands["Indentar selección"]()

    assert ("edit", "undo") in app.calls
    assert ("edit", "duplicate") in app.calls
    assert ("edit", "indent") in app.calls

    root.destroy()


def test_app_edit_command_delega_en_el_editor():
    from types import SimpleNamespace

    from core.editor_view import App

    class EditorStub:
        def __init__(self):
            self.calls = []

        def _edit_command(self, name):
            self.calls.append(name)

    editor = EditorStub()
    app = SimpleNamespace(tab_manager=SimpleNamespace(text_area=editor))

    for name in ("undo", "redo", "duplicate", "delete_line", "move_up",
                 "move_down", "copy_up", "copy_down", "insert_above",
                 "insert_below", "comment", "indent", "outdent"):
        assert App.edit_command(app, name) == "break"

    assert editor.calls == [
        "undo", "redo", "duplicate", "delete_line", "move_up", "move_down",
        "copy_up", "copy_down", "insert_above", "insert_below", "comment",
        "indent", "outdent",
    ]
