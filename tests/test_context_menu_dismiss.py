"""T-112: el menú contextual se oculta al hacer clic, Esc o abrir otro."""
import os
from types import SimpleNamespace

import pytest

pytestmark = pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="Requiere display X11")


def _editor(root):
    import customtkinter as ctk
    from core.text_area import CodeEditor

    widget = CodeEditor(root)
    widget.pack()
    root.update()
    widget.async_highlighter.cancel()
    widget._apply_highlighting = lambda *args, **kwargs: None
    return widget


def _event(**kwargs):
    base = dict(keysym="Escape", char="", state=0, x=10, y=10, x_root=10, y_root=10)
    base.update(kwargs)
    return SimpleNamespace(**base)


def test_escape_oculta_el_menu():
    import customtkinter as ctk

    root = ctk.CTk()
    root.geometry("800x600")
    root.update()
    editor = _editor(root)
    editor._show_context_menu(_event())

    assert editor.context_menu is not None
    editor._on_completion_hide(_event(keysym="Escape"))
    assert editor.context_menu is None

    editor.destroy()
    root.destroy()


def test_click_izquierdo_oculta_el_menu():
    import customtkinter as ctk

    root = ctk.CTk()
    root.geometry("800x600")
    root.update()
    editor = _editor(root)
    editor._show_context_menu(_event())

    editor._on_click_ghost_clear(_event())
    assert editor.context_menu is None

    editor.destroy()
    root.destroy()


def test_evento_real_de_clic_izquierdo_cierra_el_menu():
    import customtkinter as ctk

    root = ctk.CTk()
    root.geometry("800x600")
    root.update()
    editor = _editor(root)
    editor._show_context_menu(_event())
    assert editor.context_menu is not None

    editor._textbox.event_generate("<Button-1>", when="now", x=10, y=10)
    root.update()
    assert editor.context_menu is None

    editor.destroy()
    root.destroy()


def test_bindings_globales_y_reaperturas_no_acumulan(monkeypatch):
    import customtkinter as ctk
    import tkinter as tk
    from ui import editor_context_menu as ecm

    monkeypatch.setattr(tk.Menu, "tk_popup", lambda self, x, y: None)
    root = ctk.CTk()
    root.geometry("800x600")
    root.update()
    editor = _editor(root)
    toplevel = editor.winfo_toplevel()

    before = len(ecm._BOUND)
    base_children = len(editor.winfo_children())
    for _ in range(20):
        editor._show_context_menu(_event())
        editor._hide_context_menu()

    assert len(ecm._BOUND) == before + 1
    root.update()
    assert len(editor.winfo_children()) == base_children

    # Cerrar con un clic fuera también libera el widget.
    for _ in range(10):
        editor._show_context_menu(_event())
        ecm._on_root_event(SimpleNamespace(widget=editor))
    root.update()
    assert len(editor.winfo_children()) == base_children

    # Un clic sobre el propio menú no debe cerrarlo; uno fuera, sí.
    editor._show_context_menu(_event())
    menu = editor.context_menu
    ecm._on_root_event(SimpleNamespace(widget=menu.menu))
    assert editor.context_menu is menu
    ecm._on_root_event(SimpleNamespace(widget=editor))
    assert editor.context_menu is None

    editor.destroy()
    root.destroy()


def test_segundo_click_derecho_reemplaza_el_menu():
    import customtkinter as ctk

    root = ctk.CTk()
    root.geometry("800x600")
    root.update()
    editor = _editor(root)
    editor._show_context_menu(_event(x_root=10, y_root=10))
    first = editor.context_menu

    editor._show_context_menu(_event(x_root=40, y_root=40))
    second = editor.context_menu

    assert first is not second
    assert first.hidden is True
    assert second.hidden is False

    second.hide()
    editor.destroy()
    root.destroy()
