"""T-110: el popup de snippets no debe solaparse con el de Jedi."""
import os
from types import SimpleNamespace

import pytest

pytestmark = pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="Requiere display X11")


def _editor(root, tmp_path):
    import customtkinter as ctk
    from core.text_area import CodeEditor

    widget = CodeEditor(root)
    widget.pack()
    root.update()
    widget.async_highlighter.cancel()
    widget._apply_highlighting = lambda *args, **kwargs: None
    widget.file_path = str(tmp_path / "main.py")
    widget.insert("1.0", "fo")
    widget.mark_set("insert", "1.2")
    return widget


def test_ctrl_shift_space_no_dispara_jedi(tmp_path):
    import customtkinter as ctk

    root = ctk.CTk()
    root.geometry("800x600")
    root.update()
    editor = _editor(root, tmp_path)

    jedi_calls = []
    editor.show_completions = lambda *args, **kwargs: jedi_calls.append(1)

    # Ctrl+Shift+Space: binding de snippets + KeyRelease con Control|Shift.
    state = 0x4 | 0x1
    editor._textbox.focus_set()
    editor._textbox.event_generate("<KeyPress>", keysym="space", state=state, when="now")
    editor._textbox.event_generate("<KeyRelease>", keysym="space", state=state, when="now")
    root.update()

    assert jedi_calls == [], "Ctrl+Shift+Space no debe pedir completions a Jedi"
    assert editor.snippet_popup is not None
    assert editor.completion_popup is None

    editor.snippet_popup.hide()
    editor.destroy()
    root.destroy()


def test_resultado_jedi_en_vuelo_no_se_superpone(tmp_path):
    import customtkinter as ctk

    root = ctk.CTk()
    root.geometry("800x600")
    root.update()
    editor = _editor(root, tmp_path)

    # Jedi en vuelo, después se abre el popup de snippets.
    editor.show_completions()
    editor.show_snippet_completions()
    root.update()

    # Simular una publicación tardía con la generación vigente.
    generation = editor._completion_generation
    editor._completion_payload = (generation, [SimpleNamespace(name="fake")])
    editor._poll_completions(generation)
    root.update()

    assert editor.completion_popup is None, "el resultado tardío de Jedi se superpuso"
    assert editor.snippet_popup is not None

    editor.snippet_popup.hide()
    editor.destroy()
    root.destroy()
