"""Reemplazo del prefijo escrito antes del cursor al aceptar una sugerencia.

Todos los caminos de autocompletado (Jedi, IA, snippets y ghost text) usan
estas funciones para evitar concatenar el prefijo: ``cla`` + ``class`` debe
dar ``class``, no ``claclass``.
"""
from __future__ import annotations

import re
import tkinter
from typing import Any

_WORD_PREFIX = re.compile(r"[A-Za-z_]\w*$")


def current_word_prefix(text_widget: Any) -> str:
    """Devuelve la palabra (parcial) escrita justo antes del cursor."""
    try:
        line, col = map(int, text_widget.index(tkinter.INSERT).split("."))
        text_before = text_widget.get(f"{line}.0", f"{line}.{col}")
        match = _WORD_PREFIX.search(text_before)
        return match.group(0) if match else ""
    except (ValueError, tkinter.TclError, AttributeError):
        return ""


def replace_current_prefix(text_widget: Any, replacement: str) -> None:
    """Sustituye el prefijo antes del cursor por ``replacement``.

    Si no hay prefijo, ``replacement`` se inserta simple y llanamente.
    La indentación y el resto de la línea se conservan.
    """
    try:
        cursor = text_widget.index(tkinter.INSERT)
        line, col = map(int, cursor.split("."))
        text_before = text_widget.get(f"{line}.0", f"{line}.{col}")
        match = _WORD_PREFIX.search(text_before)
        if match:
            text_widget.delete(f"{line}.{match.start()}", cursor)
        text_widget.insert(tkinter.INSERT, replacement)
    except (ValueError, tkinter.TclError, AttributeError):
        return
