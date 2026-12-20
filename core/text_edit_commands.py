"""Operaciones de edición repetitivas estilo VS Code (T-108).

Las funciones trabajan sobre el widget de texto y devuelven la posición
donde debe quedar el cursor. Se prueban con un `tkinter.Text` real.
"""
from __future__ import annotations

import tkinter
from typing import Tuple

def reset_undo_stack(widget) -> None:
    """Limpiar la pila de undo tras una escritura programática (T-122).

    Cargar un archivo o cambiar de pestaña no es una acción del usuario: si
    queda en el historial, un ``Ctrl+Z`` posterior puede borrar el contenido
    recién cargado o restaurar el de la pestaña anterior.
    """
    target = getattr(widget, "_textbox", widget)
    try:
        target.edit_reset()
    except (AttributeError, tkinter.TclError):
        pass


_COMMENT = {
    "python": ("#", ""), "javascript": ("//", ""), "typescript": ("//", ""),
    "java": ("//", ""), "c": ("//", ""), "cpp": ("//", ""),
    "go": ("//", ""), "rust": ("//", ""),
    "html": ("<!--", "-->"), "css": ("/*", "*/"),
}


def _state(widget) -> tuple[list[str], int, int]:
    line, col = map(int, widget.index(tkinter.INSERT).split("."))
    lines = widget.get("1.0", "end-1c").split("\n") or [""]
    return lines, line, col


def _write(widget, lines: list[str], line: int, col: int) -> None:
    widget.delete("1.0", "end")
    widget.insert("1.0", "\n".join(lines))
    line = max(1, min(line, len(lines)))
    widget.mark_set(tkinter.INSERT, f"{line}.{col}")


def duplicate_line(widget) -> Tuple[int, int]:
    lines, line, col = _state(widget)
    widget.insert(f"{line}.0", lines[line - 1] + "\n")
    widget.mark_set(tkinter.INSERT, f"{line + 1}.{col}")
    return line + 1, col


def delete_line(widget) -> Tuple[int, int]:
    lines, line, col = _state(widget)
    if len(lines) == 1:
        widget.delete("1.0", "end")
    elif line < len(lines):
        widget.delete(f"{line}.0", f"{line + 1}.0")
    else:
        widget.delete(f"{line - 1}.end", "end")
    widget.mark_set(tkinter.INSERT, f"{line}.0")
    return line, 0


def move_line(widget, direction: int) -> Tuple[int, int]:
    lines, line, col = _state(widget)
    target = line + direction
    if target < 1 or target > len(lines):
        return line, col
    lines[line - 1], lines[target - 1] = lines[target - 1], lines[line - 1]
    _write(widget, lines, target, col)
    return target, col


def copy_line(widget, direction: int) -> Tuple[int, int]:
    lines, line, col = _state(widget)
    target = line + direction
    if target < 1 or target > len(lines) + 1:
        return line, col
    lines.insert(target - 1, lines[line - 1])
    _write(widget, lines, target if direction > 0 else line + 1, col)
    return target if direction > 0 else line + 1, col


def insert_line(widget, above: bool = False) -> Tuple[int, int]:
    lines, line, col = _state(widget)
    indent = lines[line - 1][: len(lines[line - 1]) - len(lines[line - 1].lstrip())]
    index = line - 1 if above else line
    lines.insert(index, indent)
    new_line = line if above else line + 1
    _write(widget, lines, new_line, len(indent))
    return new_line, len(indent)


def toggle_comment(widget, language: str = "python") -> Tuple[int, int]:
    lines, line, col = _state(widget)
    marker, closing = _COMMENT.get(str(language).lower(), ("#", ""))
    original = lines[line - 1]
    stripped = original.lstrip()
    if stripped.startswith(marker):
        idx = original.find(marker)
        body = original[idx + len(marker):].lstrip()
        if closing:
            suffix = " " + closing
            if body.endswith(suffix):
                body = body[:-len(suffix)]
        lines[line - 1] = original[:idx] + body
        delta = -(len(marker) + (1 if not closing else 0))
    else:
        indent = original[: len(original) - len(stripped)]
        suffix = f" {closing}" if closing else ""
        lines[line - 1] = indent + marker + " " + stripped + suffix
        delta = len(marker) + 1
    _write(widget, lines, line, max(0, col + delta))
    return line, max(0, col + delta)


def smart_backspace(widget, indent_size: int = 4) -> bool:
    """Retroceso que recorre niveles de indentación (T-123).

    Devuelve ``True`` si la tecla fue consumida; con selección activa o en
    texto normal delega en el borrado por defecto del widget.
    """
    try:
        if widget.tag_ranges("sel"):
            return False
    except (AttributeError, tkinter.TclError):
        return False

    try:
        line, col = map(int, widget.index(tkinter.INSERT).split("."))
        text = widget.get(f"{line}.0", f"{line}.end")
    except (AttributeError, ValueError, tkinter.TclError):
        return False

    prefix = text[:col]
    if prefix and all(char in " \t" for char in prefix):
        # Un tab equivale a un nivel completo (4 columnas).
        width = sum(indent_size if char == "\t" else 1 for char in prefix)
        step = width - ((width - 1) // indent_size) * indent_size
        removed = 0
        count = 0
        for char in reversed(prefix):
            removed += indent_size if char == "\t" else 1
            count += 1
            if removed >= step:
                break
        target = col - count
        widget.delete(f"{line}.{target}", f"{line}.{col}")
        widget.mark_set(tkinter.INSERT, f"{line}.{target}")
        return True

    if col == 0 and text and text[0] in " \t":
        leading = text[: len(text) - len(text.lstrip(" \t"))]
        count = 1 if leading[0] == "\t" else min(indent_size, len(leading))
        widget.delete(f"{line}.0", f"{line}.{count}")
        widget.mark_set(tkinter.INSERT, f"{line}.0")
        return True

    return False


def indent_selection(widget, outdent: bool = False) -> Tuple[int, int]:
    lines, line, col = _state(widget)
    try:
        start = widget.index("sel.first")
        end = widget.index("sel.last")
        first = int(start.split(".")[0])
        last = int(end.split(".")[0])
    except tkinter.TclError:
        first = last = line
    for i in range(first - 1, last):
        if outdent:
            lines[i] = lines[i][4:] if lines[i].startswith("    ") else lines[i].lstrip()
        else:
            lines[i] = "    " + lines[i]
    _write(widget, lines, line, max(0, col + (-4 if outdent else 4)))
    return line, max(0, col + (-4 if outdent else 4))
