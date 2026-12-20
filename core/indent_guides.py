"""Guías visuales de indentación (T-124).

Se marcan los caracteres de whitespace situados en cada tab stop con un tag
de borde; al repetirse línea a línea forman una línea vertical tenue, sin
añadir caracteres al contenido que se guarda en disco.
"""
from __future__ import annotations

import tkinter

TAG = "indent_guide"
INDENT_SIZE = 4


def _target(widget):
    """Text subyacente de un ``CTkTextbox`` (o el widget si ya es un Text)."""
    return getattr(widget, "_textbox", widget)


def configure_tag(widget) -> None:
    try:
        _target(widget).tag_configure(TAG, borderwidth=1, relief="groove")
    except (AttributeError, tkinter.TclError):
        pass


def visible_start(widget) -> int:
    """Primera línea visible (o 1 si el widget aún no tiene geometría)."""
    try:
        text = _target(widget)
        first = int(text.index("@0,0").split(".")[0])
        return max(1, first - 2)
    except (AttributeError, ValueError, tkinter.TclError):
        return 1


def apply_indent_guides(widget, max_lines: int = 2000, start_line: int = 1) -> None:
    """Reaplica las guías desde ``start_line`` hasta ``max_lines`` líneas."""
    text = _target(widget)
    configure_tag(widget)
    try:
        first = max(1, int(start_line))
        # Solo se refresca la ventana indicada: borrar TODO dejaría sin guías
        # el resto del archivo hasta la siguiente edición.
        text.tag_remove(TAG, f"{first}.0", f"{first + max_lines}.end")
        total = int(text.index("end-1c").split(".")[0])
        for line in range(first, min(total, first + max_lines - 1) + 1):
            raw = text.get(f"{line}.0", f"{line}.end")
            column = 0
            char_index = 0
            for char in raw:
                if char not in " \t":
                    break
                if column % INDENT_SIZE == 0:
                    text.tag_add(TAG, f"{line}.{char_index}", f"{line}.{char_index + 1}")
                column += INDENT_SIZE if char == "\t" else 1
                char_index += 1
    except (AttributeError, ValueError, tkinter.TclError):
        pass
