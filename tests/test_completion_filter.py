"""T-102: el popup permanece abierto y se re-filtra mientras se escribe."""
import os
import time
from types import SimpleNamespace

import pytest

pytestmark = pytest.mark.skipif(
    not os.environ.get("DISPLAY"), reason="Requiere display X11"
)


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


class FakeScript:
    def __init__(self, code, path=None):
        pass

    def complete(self, line, column):
        return [
            SimpleNamespace(name="class"),
            SimpleNamespace(name="clear"),
            SimpleNamespace(name="closure"),
        ]


def _wait_for_popup(widget, root):
    for _ in range(60):
        root.update()
        if widget.completion_popup:
            return widget.completion_popup
        time.sleep(0.01)
    return None


def _type_key(widget, char, root):
    widget.insert("insert", char)
    widget.on_key_release(SimpleNamespace(keysym=char, char=char, state=0))
    root.update()


def _items(popup):
    return [popup.listbox.get(i) for i in range(popup.listbox.size())]


def test_popup_stays_open_and_filters_while_typing(editor, monkeypatch):
    widget, root = editor
    widget.insert("1.0", "cl")
    widget.mark_set("insert", "1.2")
    monkeypatch.setattr("core.text_area.jedi.Script", FakeScript)
    widget.show_completions()
    popup = _wait_for_popup(widget, root)
    assert popup is not None
    assert {"class", "clear", "closure"} <= set(_items(popup))

    _type_key(widget, "a", root)
    assert widget.completion_popup is popup
    assert "class" in _items(popup)

    _type_key(widget, "s", root)
    assert widget.completion_popup is popup
    assert "class" in _items(popup)

    _type_key(widget, "x", root)
    assert not popup.winfo_viewable()
    assert widget.completion_popup is popup


def test_hidden_popup_does_not_capture_navigation(editor, monkeypatch):
    widget, root = editor
    widget.insert("1.0", "cl")
    widget.mark_set("insert", "1.2")
    monkeypatch.setattr("core.text_area.jedi.Script", FakeScript)
    widget.show_completions()
    popup = _wait_for_popup(widget, root)
    assert popup is not None

    _type_key(widget, "x", root)
    assert not popup.winfo_viewable()
    before = widget.get("1.0", "end-1c")
    event = SimpleNamespace(keysym="Return")
    assert widget._on_completion_select(event) == "break"
    assert widget.get("1.0", "end-1c") == before + "\n"


def test_filter_keeps_valid_index(editor, monkeypatch):
    widget, root = editor
    widget.insert("1.0", "cl")
    widget.mark_set("insert", "1.2")
    monkeypatch.setattr("core.text_area.jedi.Script", FakeScript)
    widget.show_completions()
    popup = _wait_for_popup(widget, root)
    assert popup is not None

    popup.listbox.selection_clear(0, "end")
    popup.listbox.selection_set(1)
    popup.filter("cl")
    assert popup.listbox.curselection()[0] == 1


def test_filter_keeps_valid_selection(editor, monkeypatch):
    widget, root = editor
    widget.insert("1.0", "cl")
    widget.mark_set("insert", "1.2")
    monkeypatch.setattr("core.text_area.jedi.Script", FakeScript)
    widget.show_completions()
    popup = _wait_for_popup(widget, root)
    assert popup is not None

    popup.listbox.selection_clear(0, "end")
    popup.listbox.selection_set(2)
    popup.filter("clo")
    assert popup.listbox.curselection()[0] == 0


def test_popup_reopens_on_backspace(editor, monkeypatch):
    widget, root = editor
    widget.insert("1.0", "cl")
    widget.mark_set("insert", "1.2")
    monkeypatch.setattr("core.text_area.jedi.Script", FakeScript)
    widget.show_completions()
    popup = _wait_for_popup(widget, root)
    assert popup is not None

    _type_key(widget, "x", root)  # ningún match → oculto
    assert not popup.winfo_viewable()
    assert widget.completion_popup is popup

    widget.delete("insert-1c", "insert")
    widget.on_key_release(SimpleNamespace(keysym="BackSpace", char="", state=0))
    root.update()
    assert widget.completion_popup is popup
    assert popup.winfo_viewable()
    assert {"class", "clear", "closure"} <= set(_items(popup))


def test_snippet_popup_filters_while_typing(editor):
    widget, root = editor
    widget.insert("1.0", "f")
    widget.mark_set("insert", "1.1")
    widget.show_snippet_completions()
    root.update()
    popup = widget.snippet_popup
    assert popup is not None
    assert any(item.startswith("for") for item in _items(popup))

    _type_key(widget, "o", root)
    assert widget.snippet_popup is popup
    assert all(item.startswith("fo") for item in _items(popup))


def test_snippet_typing_reaches_editor(editor):
    widget, root = editor
    widget.insert("1.0", "f")
    widget.mark_set("insert", "1.1")
    widget.show_snippet_completions()
    root.update()
    popup = widget.snippet_popup
    assert popup is not None

    widget.insert("insert", "o")
    widget._textbox.event_generate("<KeyRelease>", when="now", keysym="o")
    root.update()
    assert widget.snippet_popup is popup
    assert all(item.startswith("fo") for item in _items(popup))
