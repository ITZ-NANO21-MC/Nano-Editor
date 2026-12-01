"""Visualización de la cobertura en el editor."""
from collections.abc import Iterable


def apply_coverage(text_widget, covered: Iterable[int], missing: Iterable[int]) -> int:
    """Marcar las líneas cubiertas y no cubiertas en el widget de texto."""
    widget = getattr(text_widget, "_textbox", text_widget)
    if widget is None:
        return 0
    widget.tag_configure("covered", background="#E8F5E9")
    widget.tag_configure("uncovered", background="#FFEBEE")
    count = 0
    for line in covered:
        widget.tag_add("covered", f"{line}.0", f"{line}.end")
        count += 1
    for line in missing:
        widget.tag_add("uncovered", f"{line}.0", f"{line}.end")
        count += 1
    return count


def clear_coverage(text_widget) -> None:
    """Quitar las marcas de cobertura del widget de texto."""
    widget = getattr(text_widget, "_textbox", text_widget)
    if widget is None:
        return
    for tag in ("covered", "uncovered"):
        widget.tag_remove(tag, "1.0", "end")
