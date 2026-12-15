"""T-100: proveedor estático de keywords por lenguaje."""
import os
import time
from types import SimpleNamespace

import pytest

from core.completion_provider import keyword_suggestions, keywords_for, merge_unique


def test_javascript_function_suggestion():
    names = [item.name for item in keyword_suggestions("javascript", "funct")]
    assert "function" in names


def test_aliases_and_all_languages():
    assert keywords_for("js") == keywords_for("javascript")
    assert keywords_for("py") == keywords_for("python")
    for language in (
        "python", "javascript", "typescript", "java", "c", "cpp",
        "go", "rust", "html", "css",
    ):
        assert keywords_for(language), f"sin keywords para {language}"


def test_prefix_filter_and_limit():
    names = [item.name for item in keyword_suggestions("python", "cl", limit=5)]
    assert names
    assert all(name.lower().startswith("cl") for name in names)
    assert len(names) <= 5


@pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="Requiere display X11")
def test_javascript_completion_in_editor(tmp_path, monkeypatch):
    import customtkinter as ctk
    from core.text_area import CodeEditor

    root = ctk.CTk()
    root.geometry("900x600")
    root.update()
    editor = CodeEditor(root)
    editor.pack()
    root.update()
    editor.async_highlighter.cancel()
    editor._apply_highlighting = lambda *args, **kwargs: None
    editor.file_path = str(tmp_path / "main.js")
    editor.insert("1.0", "funct")
    editor.mark_set("insert", "1.5")

    editor.show_completions()
    popup = None
    for _ in range(60):
        root.update()
        if editor.completion_popup:
            popup = editor.completion_popup
            break
        time.sleep(0.01)
    assert popup is not None
    names = [popup.listbox.get(i) for i in range(popup.listbox.size())]
    assert "function" in names
    root.destroy()


def test_merge_unique_preserves_order():
    merged = merge_unique(
        [SimpleNamespace(name="class")],
        [SimpleNamespace(name="class"), SimpleNamespace(name="clear")],
    )
    assert [item.name for item in merged] == ["class", "clear"]
