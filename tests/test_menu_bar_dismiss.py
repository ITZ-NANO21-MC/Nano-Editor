"""T-116: el desplegable de la barra superior se cierra con clic fuera o Esc."""
import os
from types import SimpleNamespace

import pytest

pytestmark = pytest.mark.skipif(
    not os.environ.get("DISPLAY"), reason="Requiere display X11"
)

from ui import menu_bar as mb
from ui.menu_bar import ModernMenuBar


class FakeApp:
    def __getattr__(self, name):
        return lambda *args, **kwargs: None


def _bar(root, monkeypatch):
    # Evitamos postear realmente: solo nos interesa el ciclo de vida del menú.
    monkeypatch.setattr("tkinter.Menu.tk_popup", lambda self, x, y: None)
    return ModernMenuBar(root, FakeApp())


def _button(bar, label="File"):
    return next(b for b in bar.menu_buttons if b.cget("text") == label)


def _click(widget):
    return SimpleNamespace(widget=widget, keysym="Button-1", char="", state=0)


def test_clic_fuera_cierra_el_desplegable(monkeypatch):
    import tkinter as tk

    root = tk.Tk()
    root.withdraw()
    bar = _bar(root, monkeypatch)
    button = _button(bar)
    outside = tk.Frame(root)

    bar.show_dropdown(button)
    assert bar._dropdown is not None

    mb._on_root_event(_click(outside))

    assert bar._dropdown is None
    root.destroy()


def test_escape_cierra_el_desplegable(monkeypatch):
    import tkinter as tk

    root = tk.Tk()
    root.withdraw()
    bar = _bar(root, monkeypatch)

    bar.show_dropdown(_button(bar))
    assert bar._dropdown is not None

    mb._on_root_event(SimpleNamespace(widget=root, keysym="Escape", char="", state=0))

    assert bar._dropdown is None
    root.destroy()


def test_clic_dentro_del_menu_no_lo_cierra(monkeypatch):
    import tkinter as tk

    root = tk.Tk()
    root.withdraw()
    bar = _bar(root, monkeypatch)

    bar.show_dropdown(_button(bar))
    menu = bar._dropdown
    assert menu is not None

    mb._on_root_event(_click(menu))

    assert bar._dropdown is menu
    bar._dismiss_dropdown()
    root.destroy()


def test_abrir_otro_boton_no_cierra_el_nuevo(monkeypatch):
    import tkinter as tk

    root = tk.Tk()
    root.withdraw()
    bar = _bar(root, monkeypatch)
    file_button = _button(bar, "File")
    edit_button = _button(bar, "Edit")

    bar.show_dropdown(file_button)
    first = bar._dropdown
    bar.show_dropdown(edit_button)
    second = bar._dropdown
    root.update()  # el <Unmap> diferido del menú anterior no debe cerrar este

    # El bindings de toplevel se dispara después del command del botón.
    mb._on_root_event(_click(edit_button))

    assert first is not second
    assert bar._dropdown is second
    bar._dismiss_dropdown()
    root.destroy()


def test_clic_real_en_boton_no_cierra_el_desplegable(monkeypatch):
    """El clic real llega al canvas interno del CTkButton, no al botón."""
    import customtkinter as ctk

    root = ctk.CTk()
    root.geometry("900x500")
    root.update()
    bar = _bar(root, monkeypatch)
    bar.pack(fill="x")
    root.update()
    bar.show_dropdown(_button(bar, "File"))
    root.update()  # los bindings del toplevel ya están instalados

    canvas = _button(bar, "Edit")._canvas
    canvas.update()
    canvas.event_generate(
        "<Button-1>", when="now",
        x=canvas.winfo_width() // 2, y=canvas.winfo_height() // 2,
    )
    root.update()

    assert bar._dropdown is not None
    bar._dismiss_dropdown()
    root.update()
    root.destroy()


def test_escape_con_popup_activo_cierra_el_desplegable(monkeypatch):
    """Un popup del editor no debe bloquear el Escape del desplegable."""
    import customtkinter as ctk

    from core.text_area import CodeEditor

    root = ctk.CTk()
    root.geometry("800x600")
    root.update()
    editor = CodeEditor(root)
    editor.pack()
    root.update()
    editor.async_highlighter.cancel()
    editor._apply_highlighting = lambda *args, **kwargs: None
    editor.snippet_popup = SimpleNamespace(hide=lambda: None)
    bar = _bar(root, monkeypatch)
    bar.pack(fill="x")
    root.update()

    bar.show_dropdown(_button(bar))
    assert bar._dropdown is not None
    editor._textbox.focus_set()
    editor._textbox.event_generate("<KeyPress>", keysym="Escape", when="now")
    root.update()

    assert bar._dropdown is None
    editor.destroy()
    root.destroy()


def test_reaperturas_no_acumulan_widgets(monkeypatch):
    import tkinter as tk

    root = tk.Tk()
    root.withdraw()
    bar = _bar(root, monkeypatch)
    button = _button(bar)
    root.update()
    base_children = len(bar.winfo_children())

    for _ in range(20):
        bar.show_dropdown(button)
        bar._dismiss_dropdown()

    root.update()
    assert len(bar.winfo_children()) == base_children
    root.destroy()


def test_evento_real_de_clic_fuera_cierra_el_desplegable(monkeypatch):
    import tkinter as tk

    root = tk.Tk()
    root.geometry("400x300")
    root.update()
    bar = _bar(root, monkeypatch)
    bar.pack()
    root.update()
    outside = tk.Frame(root, width=100, height=100)
    outside.place(x=10, y=100)
    root.update()

    bar.show_dropdown(_button(bar))
    assert bar._dropdown is not None

    outside.event_generate("<Button-1>", when="now", x=5, y=5)
    root.update()

    assert bar._dropdown is None
    root.destroy()
