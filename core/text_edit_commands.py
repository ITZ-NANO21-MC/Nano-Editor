"""Operaciones de edición repetitivas estilo VS Code (T-108).

Las funciones trabajan sobre el widget de texto y devuelven la posición
donde debe quedar el cursor. Se prueban con un `tkinter.Text` real.
"""
from __future__ import annotations

import tkinter
from typing import Tuple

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
