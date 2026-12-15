"""T-108: comandos de edición repetitivos y undo/redo."""
import os

import pytest

from core import text_edit_commands as edits

pytestmark = pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="Requiere display X11")


@pytest.fixture
def text():
    import tkinter as tk

    root = tk.Tk()
    root.withdraw()
    widget = tk.Text(root)
    widget.pack()
    widget.insert("1.0", "a\nb\nc")
    yield widget
    root.destroy()


def _text(widget):
    return widget.get("1.0", "end-1c")


def test_duplicate_line(text):
    text.mark_set("insert", "2.0")
    edits.duplicate_line(text)
    assert _text(text) == "a\nb\nb\nc"


def test_duplicate_last_line(text):
    text.mark_set("insert", "3.1")
    edits.duplicate_line(text)
    assert _text(text) == "a\nb\nc\nc"


def test_toggle_html_comment(text):
    text.delete("1.0", "end")
    text.insert("1.0", "<div>x</div>")
    text.mark_set("insert", "1.6")
    edits.toggle_comment(text, "html")
    assert _text(text) == "<!-- <div>x</div> -->"
    edits.toggle_comment(text, "html")
    assert _text(text) == "<div>x</div>"


def test_delete_line(text):
    text.mark_set("insert", "2.0")
    edits.delete_line(text)
    assert _text(text) == "a\nc"


def test_move_line(text):
    text.mark_set("insert", "2.0")
    edits.move_line(text, -1)
    assert _text(text) == "b\na\nc"
    edits.move_line(text, 1)
    assert _text(text) == "a\nb\nc"


def test_copy_line(text):
    text.mark_set("insert", "2.0")
    edits.copy_line(text, 1)
    assert _text(text) == "a\nb\nb\nc"


def test_insert_line_with_indent(text):
    text.delete("1.0", "end")
    text.insert("1.0", "    x = 1")
    text.mark_set("insert", "1.9")
    edits.insert_line(text)
    assert _text(text) == "    x = 1\n    "


def test_toggle_comment(text):
    text.delete("1.0", "end")
    text.insert("1.0", "    x = 1")
    text.mark_set("insert", "1.9")
    edits.toggle_comment(text, "python")
    assert _text(text) == "    # x = 1"
    edits.toggle_comment(text, "python")
    assert _text(text) == "    x = 1"


def test_indent_selection(text):
    text.delete("1.0", "end")
    text.insert("1.0", "x = 1")
    text.tag_add("sel", "1.0", "1.5")
    edits.indent_selection(text)
    assert _text(text) == "    x = 1"
    edits.indent_selection(text, outdent=True)
    assert _text(text) == "x = 1"


def test_undo_redo_in_editor():
    import customtkinter as ctk
    from core.text_area import CodeEditor

    root = ctk.CTk()
    root.geometry("800x600")
    root.update()
    widget = CodeEditor(root)
    widget.pack()
    root.update()
    widget.async_highlighter.cancel()
    widget._apply_highlighting = lambda *args, **kwargs: None
    widget._textbox.tk.call(widget._textbox._w, "edit", "separator")
    widget.insert("1.0", "a\nb\nc")
    widget._textbox.tk.call(widget._textbox._w, "edit", "separator")
    widget.mark_set("insert", "2.0")
    widget._edit_command("duplicate")
    assert widget.get("1.0", "end-1c") == "a\nb\nb\nc"
    widget._edit_command("undo")
    assert widget.get("1.0", "end-1c") == "a\nb\nc"
    widget._edit_command("redo")
    assert widget.get("1.0", "end-1c") == "a\nb\nb\nc"
    root.destroy()
