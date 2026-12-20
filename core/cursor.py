"""Utilidades de visibilidad del cursor (T-121)."""
from __future__ import annotations

import tkinter


def keep_cursor_visible(widget) -> None:
    """Hacer visible el cursor y sincronizar el gutter si existe.

    La intercepción de ``yscrollcommand`` del editor (para sincronizar los
    números de línea) evita que Tk desplace la vista automáticamente al
    insertar texto, así que el desplazamiento se fuerza de forma explícita.
    """
    try:
        widget.see(tkinter.INSERT)
        line_numbers = getattr(widget, "line_numbers", None)
        if line_numbers is not None:
            line_numbers.redraw()
    except (AttributeError, tkinter.TclError):
        pass
