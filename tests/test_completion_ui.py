"""T-095: autocompletado sin bloquear la UI y popup cerrable con Esc/Tab."""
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


class SlowScript:
    """Imita a Jedi con un cómputo lento."""

    def __init__(self, code, path=None):
        pass

    def complete(self, line, column):
        time.sleep(0.3)
        return [SimpleNamespace(name="class")]


def _type(widget, text):
    widget.delete("1.0", "end")
    widget.insert("1.0", text)
    widget.mark_set("insert", f"1.{len(text)}")


def _wait_for_popup(widget, root):
    for _ in range(80):
        root.update()
        if widget.completion_popup:
            return widget.completion_popup
        time.sleep(0.01)
    return None


def test_show_completions_does_not_block_ui(editor, monkeypatch):
    widget, root = editor
    _type(widget, "cla")
    monkeypatch.setattr("core.text_area.jedi.Script", SlowScript)

    start = time.perf_counter()
    widget.show_completions()
    elapsed = time.perf_counter() - start
    assert elapsed < 0.2, f"show_completions bloqueó {elapsed:.3f}s"

    popup = _wait_for_popup(widget, root)
    assert popup is not None
    assert "class" in popup.listbox.get(0)


def test_escape_closes_popup_without_inserting(editor, monkeypatch):
    widget, root = editor
    _type(widget, "cla")
    monkeypatch.setattr("core.text_area.jedi.Script", SlowScript)
    widget.show_completions()
    popup = _wait_for_popup(widget, root)
    assert popup is not None

    popup._on_escape()
    assert widget.completion_popup is None
    assert widget.get("1.0", "end-1c") == "cla"


def test_escape_during_pending_computation_prevents_popup(editor, monkeypatch):
    widget, root = editor
    _type(widget, "cla")
    monkeypatch.setattr("core.text_area.jedi.Script", SlowScript)
    widget.show_completions()
    assert widget._completion_poll_after is not None

    widget._on_completion_hide(None)
    for _ in range(60):
        root.update()
        time.sleep(0.01)
    assert widget.completion_popup is None


def test_escape_key_hides_popup(editor, monkeypatch):
    widget, root = editor
    _type(widget, "cla")
    monkeypatch.setattr("core.text_area.jedi.Script", SlowScript)
    widget.show_completions()
    popup = _wait_for_popup(widget, root)
    assert popup is not None

    widget._textbox.focus_force()
    widget._textbox.event_generate("<Escape>", when="now")
    root.update()
    assert widget.completion_popup is None
    assert widget.get("1.0", "end-1c") == "cla"


def test_tab_key_accepts_suggestion(editor, monkeypatch):
    widget, root = editor
    _type(widget, "cla")
    monkeypatch.setattr("core.text_area.jedi.Script", SlowScript)
    widget.show_completions()
    popup = _wait_for_popup(widget, root)
    assert popup is not None

    widget._textbox.focus_force()
    widget._textbox.event_generate("<Tab>", when="now")
    root.update()
    assert widget.get("1.0", "end-1c") == "class"
    assert widget.completion_popup is None


def test_latest_completion_wins_over_slower_one(editor, monkeypatch):
    widget, root = editor
    _type(widget, "cla")
    calls = []

    class Slow:
        def __init__(self, code, path=None):
            self.index = len(calls)
            self.delay = 0.5 if self.index == 0 else 0.05
            self.name = "stale" if self.index == 0 else "class"
            calls.append(self)

        def complete(self, line, column):
            time.sleep(self.delay)
            return [SimpleNamespace(name=self.name)]

    monkeypatch.setattr("core.text_area.jedi.Script", Slow)
    widget.show_completions()
    widget.show_completions()
    popup = _wait_for_popup(widget, root)
    assert popup is not None
    assert "class" in popup.listbox.get(0)
    assert "stale" not in popup.listbox.get(0)


def test_tab_accepts_and_replaces_prefix(editor, monkeypatch):
    widget, root = editor
    _type(widget, "cla")
    monkeypatch.setattr("core.text_area.jedi.Script", SlowScript)
    widget.show_completions()
    popup = _wait_for_popup(widget, root)
    assert popup is not None

    popup.listbox.selection_set(0)
    popup._on_confirm_key()
    assert widget.get("1.0", "end-1c") == "class"
    assert widget.completion_popup is None
