"""Importación de temas de color de VSCode."""
import json
import os
from dataclasses import dataclass, field
from typing import Any

COLOR_MAP = {
    "editor.background": "background",
    "editor.foreground": "foreground",
    "editorCursor.foreground": "cursor",
    "sideBar.background": "sidebar",
    "statusBar.background": "status_bar",
}


@dataclass
class ThemeSpec:
    """Colores normalizados de un tema importado."""

    name: str
    colors: dict[str, str] = field(default_factory=dict)


def parse_vscode_theme(path: str) -> ThemeSpec:
    """Leer un tema `.json` de VSCode y normalizar sus colores."""
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError("El tema debe ser un objeto JSON")
    raw = data.get("colors", {})
    if not isinstance(raw, dict):
        raw = {}
    colors = {
        target: raw[source]
        for source, target in COLOR_MAP.items()
        if isinstance(raw.get(source), str) and raw[source].startswith("#")
    }
    name = data.get("name") or os.path.splitext(os.path.basename(path))[0]
    return ThemeSpec(name=str(name), colors=colors)


def apply_theme(app: Any, theme: ThemeSpec) -> bool:
    """Aplicar los colores del tema a los widgets conocidos de la app."""
    applied = False
    tab_manager = getattr(app, "tab_manager", None)
    text_area = getattr(tab_manager, "text_area", None)
    widget = getattr(text_area, "_textbox", text_area)
    if widget is not None:
        options = {}
        if "background" in theme.colors:
            options["bg"] = theme.colors["background"]
        if "foreground" in theme.colors:
            options["fg"] = theme.colors["foreground"]
        if "cursor" in theme.colors:
            options["insertbackground"] = theme.colors["cursor"]
        if options:
            widget.configure(**options)
            applied = True
    status_bar = getattr(app, "status_bar", None)
    if status_bar is not None and "status_bar" in theme.colors:
        status_bar.configure(fg_color=theme.colors["status_bar"])
        applied = True
    return applied
