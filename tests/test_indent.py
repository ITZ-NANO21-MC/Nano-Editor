"""T-097: auto-indent al pulsar Enter y tabulación de 4 espacios."""
import os
from types import SimpleNamespace

import pytest

pytestmark = pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="Requiere display X11")


@pytest.fixture
def editor():
    import customtkinter as ctk
    from core.text_area import CodeEditor

    root = ctk.CTk()
    root.geometry("900x600")
    root.update()
    widget = CodeEditor(root)
    widget.pack()
    root.update()
    widget.async_highlighter.cancel()
    widget._apply_highlighting = lambda *args, **kwargs: None
    yield widget, root
    widget.async_highlighter.cancel()
    root.destroy()


def _event(keysym):
    return SimpleNamespace(keysym=keysym, char="\n" if keysym == "Return" else "\t")


def test_enter_keeps_indentation(editor):
    widget, _ = editor
    widget.insert("1.0", "    x = 1")
    widget.mark_set("insert", "1.9")
    widget._on_completion_select(_event("Return"))
    assert widget.get("1.0", "end-1c") == "    x = 1\n    "


def test_enter_after_colon_adds_indent(editor):
    widget, _ = editor
    widget.insert("1.0", "def f():")
    widget.mark_set("insert", "1.8")
    widget._on_completion_select(_event("Return"))
    assert widget.get("1.0", "end-1c") == "def f():\n    "


def test_enter_replaces_selection(editor):
    widget, _ = editor
    widget.insert("1.0", "abc")
    widget.tag_add("sel", "1.0", "1.3")
    widget.mark_set("insert", "1.3")
    widget._on_completion_select(_event("Return"))
    assert widget.get("1.0", "end-1c") == "\n"


def test_tab_inserts_four_spaces(editor):
    widget, _ = editor
    widget._on_completion_select(_event("Tab"))
    assert widget.get("1.0", "end-1c") == "    "
