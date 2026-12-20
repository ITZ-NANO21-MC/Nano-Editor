"""T-121: el scroll acompaña al cursor cuando se insertan saltos de línea."""
import os

import pytest


class _FakeEditor:
    """Widget mínimo que registra las llamadas a `see`."""

    def __init__(self, index="12.0"):
        self.index_value = index
        self.seen = []

    def see(self, index):
        self.seen.append(index)

    def index(self, mark):
        return self.index_value


def test_keep_cursor_visible_see_insert():
    from core.cursor import keep_cursor_visible

    import tkinter

    class _Gutter:
        def __init__(self):
            self.redraws = 0

        def redraw(self):
            self.redraws += 1

    editor = _FakeEditor(index="12.4")
    editor.line_numbers = _Gutter()
    keep_cursor_visible(editor)
    assert editor.seen == [tkinter.INSERT]
    assert editor.line_numbers.redraws == 1


def test_keep_cursor_visible_ignores_widgets_without_see():
    from core.cursor import keep_cursor_visible

    keep_cursor_visible(object())  # no debe lanzar


@pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="Requiere display X11")
def test_auto_indent_newline_scrolls_with_cursor():
    import tkinter
    from core.text_area import CodeEditor

    root = tkinter.Tk()
    root.withdraw()
    editor = None
    try:
        editor = CodeEditor(root, width=40, height=4)
        editor.pack()
        root.update()
        editor.insert("1.0", "\n".join(f"linea {i}" for i in range(1, 16)))
        editor.see("1.0")
        root.update_idletasks()
        editor.mark_set(tkinter.INSERT, "15.0")
        root.update()
        before = editor.yview()[0]
        assert before == 0.0

        editor._auto_indent_newline()
        root.update()
        after = editor.yview()[0]

        assert after > before
    finally:
        if editor is not None:
            editor.destroy()
        root.destroy()
