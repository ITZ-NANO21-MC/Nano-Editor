"""T-122: deshacer no debe borrar contenido cargado programáticamente."""
import os
from types import SimpleNamespace

import pytest
import tkinter


@pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="Requiere display X11")
def test_reset_undo_stack_leaves_content_without_history():
    from core import text_edit_commands as edits

    root = tkinter.Tk()
    root.withdraw()
    text = tkinter.Text(root, undo=True)
    try:
        text.insert("1.0", "contenido del archivo")
        edits.reset_undo_stack(text)

        with pytest.raises(tkinter.TclError):
            text.edit_undo()
        assert text.get("1.0", "end-1c") == "contenido del archivo"
    finally:
        text.destroy()
        root.destroy()


@pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="Requiere display X11")
def test_reset_undo_stack_with_real_code_editor():
    from core.text_area import CodeEditor

    root = tkinter.Tk()
    root.withdraw()
    editor = None
    try:
        editor = CodeEditor(root, width=40, height=6)
        editor.pack()
        editor.insert("1.0", "contenido real")
        editor.reset_undo_stack()
        with pytest.raises(tkinter.TclError):
            editor._textbox.edit_undo()
        assert editor.get("1.0", "end-1c") == "contenido real"
    finally:
        if editor is not None:
            editor.destroy()
        root.destroy()


class _EditorStub(tkinter.Text):
    """Text con el mínimo método extra que TabManager espera del editor."""

    file_path = None

    def highlight_text(self):
        pass


@pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="Requiere display X11")
def test_untitled_tab_does_not_restore_previous_file_on_undo():
    from core import text_edit_commands as edits
    from core.tab_manager import TabManager

    root = tkinter.Tk()
    root.withdraw()
    text = _EditorStub(root, undo=True)
    tab_file = SimpleNamespace(file_path="/tmp/archivo.py", content="linea uno\nlinea dos",
                               cursor_position="1.0", scroll_position=0.0)
    tab_new = SimpleNamespace(file_path=None, content="",
                              cursor_position="1.0", scroll_position=0.0)
    fake = SimpleNamespace(tabs=[tab_file, tab_new], current_tab_index=0, text_area=text,
                           line_numbers=None)
    try:
        TabManager._load_current_tab(fake)
        assert text.get("1.0", "end-1c") == "linea uno\nlinea dos"

        fake.current_tab_index = 1
        TabManager._load_current_tab(fake)
        assert text.get("1.0", "end-1c") == ""

        with pytest.raises(tkinter.TclError):
            text.edit_undo()
        assert text.get("1.0", "end-1c") == ""
        assert edits is not None
    finally:
        text.destroy()
        root.destroy()
