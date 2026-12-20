"""T-124: guías visuales de indentación sin modificar el contenido."""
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


def test_apply_indent_guides_marks_each_level(text):
    from core.indent_guides import TAG, apply_indent_guides

    content = "def f():\n    return 1\n        x = 2"
    text.insert("1.0", content)
    apply_indent_guides(text)

    ranges = {str(i) for i in text.tag_ranges(TAG)}
    assert "2.0" in ranges          # primer nivel (4 espacios)
    assert "3.0" in ranges          # primer nivel de la línea anidada
    assert "3.4" in ranges          # segundo nivel
    assert "1.0" not in ranges      # la línea sin indentación no lleva guía
    assert text.get("1.0", "end-1c") == content


def test_tag_is_configured_as_vertical_border(text):
    from core.indent_guides import TAG, apply_indent_guides

    apply_indent_guides(text)
    assert text.tag_cget(TAG, "relief") == "groove"
    assert int(text.tag_cget(TAG, "borderwidth")) == 1


def test_apply_indent_guides_respects_max_lines(text):
    from core.indent_guides import TAG, apply_indent_guides

    text.insert("1.0", "\n".join("    x" for _ in range(20)))
    apply_indent_guides(text, max_lines=5)

    ranges = {str(i) for i in text.tag_ranges(TAG)}
    assert "5.0" in ranges
    assert "6.0" not in ranges


def test_refreshing_a_window_keeps_guides_in_the_rest_of_the_file(text):
    from core.indent_guides import TAG, apply_indent_guides

    text.insert("1.0", "\n".join("    x" for _ in range(20)))
    apply_indent_guides(text)
    apply_indent_guides(text, max_lines=3, start_line=5)

    ranges = {str(i) for i in text.tag_ranges(TAG)}
    assert "1.0" in ranges   # intactas fuera de la ventana
    assert "5.0" in ranges   # refrescadas dentro
