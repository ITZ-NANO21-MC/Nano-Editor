"""T-123: Retroceso inteligente por niveles de indentación."""
import os

import pytest
import tkinter


@pytest.fixture
def text():
    if not os.environ.get("DISPLAY"):
        pytest.skip("Requiere display X11")
    root = tkinter.Tk()
    root.withdraw()
    widget = tkinter.Text(root, undo=True)
    yield widget
    widget.destroy()
    root.destroy()


def _backspace(widget):
    from core.text_edit_commands import smart_backspace

    handled = smart_backspace(widget)
    return handled, widget.get("1.0", "end-1c"), widget.index(tkinter.INSERT)


def test_backspace_from_first_nonspace_deletes_one_level(text):
    text.insert("1.0", "    value")
    text.mark_set(tkinter.INSERT, "1.4")
    assert _backspace(text) == (True, "value", "1.0")


def test_backspace_walks_indent_levels(text):
    text.insert("1.0", "        return 1")
    text.mark_set(tkinter.INSERT, "1.8")

    handled, content, cursor = _backspace(text)
    assert (handled, content, cursor) == (True, "    return 1", "1.4")

    handled, content, cursor = _backspace(text)
    assert (handled, content, cursor) == (True, "return 1", "1.0")


def test_backspace_deletes_to_previous_tab_stop(text):
    text.insert("1.0", "      value")  # 6 espacios
    text.mark_set(tkinter.INSERT, "1.6")
    assert _backspace(text) == (True, "    value", "1.4")


def test_backspace_at_column_zero_outdents(text):
    text.insert("1.0", "        foo")
    text.mark_set(tkinter.INSERT, "1.0")
    assert _backspace(text) == (True, "    foo", "1.0")


def test_backspace_with_selection_is_delegated(text):
    text.insert("1.0", "    value")
    text.tag_add("sel", "1.4", "1.9")
    text.mark_set(tkinter.INSERT, "1.9")
    handled, content, _ = _backspace(text)
    assert handled is False
    assert content == "    value"
