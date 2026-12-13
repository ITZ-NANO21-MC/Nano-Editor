"""T-099: la sugerencia debe reemplazar el prefijo escrito, no concatenarse."""
from types import SimpleNamespace

import customtkinter as ctk
import pytest

from core.completion_popup import CompletionPopup
from core.prefix_replacement import current_word_prefix, replace_current_prefix
from core.snippets.snippet_manager import Snippet
from core.text_area import CodeEditor


@pytest.fixture
def editor():
    root = ctk.CTk()
    root.withdraw()
    widget = CodeEditor(root)
    widget.pack()
    root.update()
    # El resaltado asíncrono no es parte de esta tarea: se cancela para que
    # ningún hilo intente llamar a after() sobre el widget ya destruido.
    widget.async_highlighter.cancel()
    widget._apply_highlighting = lambda *args, **kwargs: None
    yield widget, root
    widget.async_highlighter.cancel()
    root.destroy()


def _type(widget, text):
    widget.delete("1.0", "end")
    widget.insert("1.0", text)
    widget.mark_set("insert", f"1.{len(text)}")


def test_current_word_prefix(editor):
    widget, _ = editor
    _type(widget, "cla")
    assert current_word_prefix(widget) == "cla"


def test_replace_current_prefix(editor):
    widget, _ = editor
    _type(widget, "cla")
    replace_current_prefix(widget, "class")
    assert widget.get("1.0", "end-1c") == "class"


def test_replace_keeps_indentation(editor):
    widget, _ = editor
    _type(widget, "    cla")
    replace_current_prefix(widget, "class")
    assert widget.get("1.0", "end-1c") == "    class"


def test_editor_method(editor):
    widget, _ = editor
    _type(widget, "cla")
    widget._replace_current_prefix("class")
    assert widget.get("1.0", "end-1c") == "class"


def test_jedi_popup_replaces_prefix(editor):
    widget, _ = editor
    _type(widget, "cla")
    popup = CompletionPopup(widget.master, widget, [SimpleNamespace(name="class")])
    popup.listbox.selection_set(0)
    popup.confirm_selection()
    assert widget.get("1.0", "end-1c") == "class"


def test_snippet_replaces_prefix(editor):
    widget, _ = editor
    _type(widget, "def")
    widget._insert_snippet(Snippet(prefix="def", body="def ${1:name}():", description=""))
    assert widget.get("1.0", "end-1c").startswith("def ")


def test_ai_popup_callback_replaces_prefix(editor, monkeypatch):
    widget, root = editor
    _type(widget, "cla")

    class FakePopup:
        def __init__(self, master, text_widget, on_select):
            self.on_select = on_select

        def show(self, suggestions, x, y):
            self.on_select(suggestions[0].text)

    monkeypatch.setattr("core.text_area.AICompletionPopup", FakePopup)
    monkeypatch.setattr(widget, "bbox", lambda index: (0, 0, 10, 10))

    def fake_request(**kwargs):
        kwargs["callback"]([SimpleNamespace(text="class")])

    monkeypatch.setattr("core.text_area.completion_engine.request_completion", fake_request)
    widget.show_ai_completions()
    root.update()
    assert widget.get("1.0", "end-1c") == "class"


def test_ai_popup_keeps_prefix_for_continuation(editor, monkeypatch):
    widget, root = editor
    _type(widget, "cla")

    class FakePopup:
        def __init__(self, master, text_widget, on_select):
            self.on_select = on_select

        def show(self, suggestions, x, y):
            self.on_select(suggestions[0].text)

    monkeypatch.setattr("core.text_area.AICompletionPopup", FakePopup)
    monkeypatch.setattr(widget, "bbox", lambda index: (0, 0, 10, 10))

    def fake_request(**kwargs):
        kwargs["callback"]([SimpleNamespace(text="ss Foo:")])

    monkeypatch.setattr("core.text_area.completion_engine.request_completion", fake_request)
    widget.show_ai_completions()
    root.update()
    assert widget.get("1.0", "end-1c") == "class Foo:"


def test_ghost_text_replaces_prefix(editor):
    widget, root = editor
    _type(widget, "cla")
    widget.ghost_manager._request_pos = widget.index("insert")
    widget.ghost_manager._handle_completion([SimpleNamespace(text="class Foo:")])
    root.update()
    assert widget.get("1.0", "end-1c") == "class Foo:"


def test_ghost_clear_restores_replaced_prefix(editor):
    widget, root = editor
    _type(widget, "x = cla")
    widget.ghost_manager._request_pos = widget.index("insert")
    widget.ghost_manager._handle_completion([SimpleNamespace(text="class Foo:")])
    root.update()
    assert widget.get("1.0", "end-1c") == "x = class Foo:"
    widget.ghost_manager.clear()
    assert widget.get("1.0", "end-1c") == "x = cla"
