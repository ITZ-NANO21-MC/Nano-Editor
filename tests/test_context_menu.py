"""T-109: menú contextual con clic derecho en el editor."""
import os
import tkinter as tk

import pytest

pytestmark = pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="Requiere display X11")

from ui.editor_context_menu import EditorContextMenu


def test_menu_has_standard_entries():
    root = tk.Tk()
    root.withdraw()
    widget = tk.Text(root)
    menu = EditorContextMenu(widget)
    labels = [
        menu.menu.entrycget(i, "label")
        for i in range(menu.menu.index("end") + 1)
        if menu.menu.type(i) != "separator"
    ]
    assert {"Deshacer", "Rehacer", "Cortar", "Copiar", "Pegar", "Seleccionar todo"} <= set(labels)
    assert {"Duplicar línea", "Eliminar línea", "Comentar / descomentar"} <= set(labels)
    assert "Explicar selección" in labels
    menu.destroy()
    root.destroy()


def test_menu_entries_call_app_callbacks():
    import customtkinter as ctk
    from core.text_area import CodeEditor

    calls = []
    root = ctk.CTk()
    root.geometry("800x600")
    root.update()
    widget = CodeEditor(root)
    widget.pack()
    root.update()
    widget.async_highlighter.cancel()
    widget._apply_highlighting = lambda *args, **kwargs: None
    root.handle_goto_definition = lambda: calls.append("goto")
    root.ai_explain_code = lambda: calls.append("explain")

    menu = EditorContextMenu(widget)
    for i in range(menu.menu.index("end") + 1):
        if menu.menu.type(i) != "separator":
            label = menu.menu.entrycget(i, "label")
            if label.startswith("Ir a definición") or label.startswith("Explicar"):
                menu.menu.invoke(i)
    assert calls == ["goto", "explain"]
    menu.destroy()
    root.destroy()


def test_right_click_opens_menu(monkeypatch):
    import customtkinter as ctk
    from core.text_area import CodeEditor

    calls = []

    class FakeMenu:
        def __init__(self, editor):
            calls.append("init")

        def show(self, x, y):
            calls.append(("show", x, y))

        def destroy(self):
            pass

    monkeypatch.setattr("core.text_area.EditorContextMenu", FakeMenu)
    root = ctk.CTk()
    root.geometry("800x600")
    root.update()
    widget = CodeEditor(root)
    widget.pack()
    root.update()
    widget.async_highlighter.cancel()
    widget._apply_highlighting = lambda *args, **kwargs: None

    widget._textbox.event_generate("<Button-3>", when="now", x=10, y=10)
    root.update()
    assert "init" in calls
    assert any(isinstance(item, tuple) and item[0] == "show" for item in calls)
    root.destroy()
