"""Tests del popup de snippets y sus placeholders (T-025)."""
import os
from types import SimpleNamespace

import pytest

pytestmark = pytest.mark.skipif(
    not os.environ.get("DISPLAY"),
    reason="Requiere un display X11 (variable DISPLAY)",
)


@pytest.fixture(scope="module")
def ctk_root():
    import customtkinter as ctk

    root = ctk.CTk()
    root.geometry("900x600")
    root.update()
    yield root
    try:
        root.destroy()
    except Exception:
        pass


@pytest.fixture
def editor_env(ctk_root, tmp_path):
    from core.text_area import CodeEditor

    editor = CodeEditor(ctk_root)
    editor.pack(fill="both", expand=True)
    editor.file_path = str(tmp_path / "main.py")
    editor.highlight_text_async = lambda: None
    ctk_root.update()

    yield editor, ctk_root

    try:
        if editor.snippet_popup:
            editor.snippet_popup.hide()
        editor._clear_snippet_tabstops()
        editor.destroy()
        ctk_root.update()
    except Exception:
        pass


def _selected_text(editor):
    ranges = editor.tag_ranges("sel")
    if not ranges:
        return ""
    return editor.get(ranges[0], ranges[1])


def test_snippet_popup_shows_filtered_snippets(editor_env):
    editor, root = editor_env
    editor.insert("1.0", "fo")
    editor.mark_set("insert", "1.2")

    editor.show_snippet_completions()
    root.update()

    assert editor.snippet_popup is not None
    assert editor.snippet_popup.listbox.size() >= 1
    labels = [editor.snippet_popup.listbox.get(i) for i in range(editor.snippet_popup.listbox.size())]
    assert any(label.startswith("for") for label in labels)


def test_confirm_snippet_inserts_and_selects_first_placeholder(editor_env):
    editor, root = editor_env
    editor.insert("1.0", "fo")
    editor.mark_set("insert", "1.2")
    editor.show_snippet_completions()
    root.update()

    editor.snippet_popup.listbox.selection_clear(0, "end")
    for index in range(editor.snippet_popup.listbox.size()):
        label = editor.snippet_popup.listbox.get(index)
        if label.startswith("for"):
            editor.snippet_popup.listbox.selection_set(index)
            break

    editor._on_completion_select(SimpleNamespace(keysym="Return"))
    root.update()

    text = editor.get("1.0", "end-1c")
    assert text.startswith("for item in items:")
    assert editor.snippet_popup is None
    assert editor._snippet_tags
    assert _selected_text(editor) == "item"


def test_tab_moves_to_next_placeholder(editor_env):
    editor, root = editor_env
    editor.insert("1.0", "fo")
    editor.mark_set("insert", "1.2")
    editor.show_snippet_completions()
    root.update()

    editor.snippet_popup.listbox.selection_clear(0, "end")
    for index in range(editor.snippet_popup.listbox.size()):
        if editor.snippet_popup.listbox.get(index).startswith("for"):
            editor.snippet_popup.listbox.selection_set(index)
            break

    editor._on_completion_select(SimpleNamespace(keysym="Return"))
    root.update()
    assert _selected_text(editor) == "item"

    editor._on_completion_select(SimpleNamespace(keysym="Tab"))
    root.update()
    assert _selected_text(editor) == "items"


def test_escape_clears_placeholders(editor_env):
    editor, root = editor_env
    editor.insert("1.0", "fo")
    editor.mark_set("insert", "1.2")
    editor.show_snippet_completions()
    root.update()

    editor.snippet_popup.listbox.selection_clear(0, "end")
    editor.snippet_popup.listbox.selection_set(0)
    editor._on_completion_select(SimpleNamespace(keysym="Return"))
    root.update()

    editor._on_completion_hide(SimpleNamespace(keysym="Escape"))
    root.update()

    assert editor._snippet_tags == []


def _select_prefix(popup, prefix):
    """Selecciona la primera entrada del popup que empieza por ``prefix``."""
    popup.listbox.selection_clear(0, "end")
    for index in range(popup.listbox.size()):
        if popup.listbox.get(index).startswith(prefix):
            popup.listbox.selection_set(index)
            return


def test_enter_on_popup_listbox_inserts_snippet(editor_env):
    editor, root = editor_env
    editor.insert("1.0", "fo")
    editor.mark_set("insert", "1.2")
    editor.show_snippet_completions()
    root.update()
    popup = editor.snippet_popup
    _select_prefix(popup, "for")
    editor._textbox.focus_force()
    editor._textbox.event_generate("<Return>", when="now", keysym="Return")
    root.update()
    assert editor.get("1.0", "end-1c").startswith("for item in items:")
    assert editor.snippet_popup is None


def test_escape_on_popup_listbox_closes_without_inserting(editor_env):
    editor, root = editor_env
    editor.insert("1.0", "fo")
    editor.mark_set("insert", "1.2")
    editor.show_snippet_completions()
    root.update()
    popup = editor.snippet_popup
    editor._textbox.focus_force()
    editor._textbox.event_generate("<Escape>", when="now", keysym="Escape")
    root.update()
    assert editor.snippet_popup is None
    assert editor.get("1.0", "end-1c") == "fo"


def test_arrow_keys_move_selection_without_editing(editor_env):
    editor, root = editor_env
    editor.snippet_manager.register("foo", "print('foo')", "Extra", "python")
    editor.insert("1.0", "fo")
    editor.mark_set("insert", "1.2")
    editor.show_snippet_completions()
    root.update()
    popup = editor.snippet_popup
    before = popup.listbox.curselection()[0]
    editor._textbox.focus_force()
    editor._textbox.event_generate("<Down>", when="now", keysym="Down")
    root.update()
    assert popup.listbox.curselection()[0] != before
    assert editor.get("1.0", "end-1c") == "fo"
