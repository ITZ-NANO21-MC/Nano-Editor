"""Tabla única de atajos de teclado de NanoEditor (T-094).

Los atajos principales están declarados aquí y la ventana *Shortcuts* se
genera desde esta tabla. Las teclas contextuales del popup (Tab/Enter/Esc)
y combinaciones específicas de un widget se incluyen como entradas de
ayuda, aunque se enlacen en su propio módulo.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass


@dataclass(frozen=True)
class Shortcut:
    binding: str
    action: str
    description: str
    group: str = "Editor"
    scope: str = "global"


SHORTCUTS: tuple[Shortcut, ...] = (
    Shortcut("<Control-n>", "new_tab", "Nueva pestaña", "Archivo"),
    Shortcut("<Control-o>", "open_file", "Abrir archivo", "Archivo"),
    Shortcut("<Control-s>", "save_file", "Guardar archivo", "Archivo"),
    Shortcut("<Control-w>", "close_tab", "Cerrar pestaña", "Archivo"),
    Shortcut("<Control-f>", "find_replace", "Buscar y reemplazar", "Búsqueda"),
    Shortcut("<Control-Shift-F>", "project_search", "Buscar en proyecto", "Búsqueda"),
    Shortcut("<F12>", "goto_definition", "Ir a definición", "Navegación"),
    Shortcut("<Control-a>", "select_all", "Seleccionar todo", "Edición"),
    Shortcut("<Control-c>", "copy", "Copiar", "Edición"),
    Shortcut("<Control-x>", "cut", "Cortar", "Edición"),
    Shortcut("<Control-v>", "paste", "Pegar", "Edición"),
    Shortcut("<F2>", "rename", "Renombrar símbolo", "Edición"),
    Shortcut("<Control-e>", "extract_method", "Extraer método", "Edición"),
    Shortcut("<Control-l>", "extract_variable", "Extraer variable", "Edición"),
    Shortcut("<Control-m>", "move_to_file", "Mover a archivo", "Edición"),
    Shortcut("<Control-comma>", "settings", "Configuración", "Vistas"),
    Shortcut("<Control-Shift-E>", "explorer", "Explorador", "Vistas"),
    Shortcut("<Control-Shift-G>", "source_control", "Control de fuentes", "Vistas"),
    Shortcut("<Control-Shift-D>", "debug", "Depuración", "Vistas"),
    Shortcut("<Control-Shift-A>", "ai_assistant", "Asistente IA", "Vistas"),
    Shortcut("<Control-Shift-X>", "extensions", "Extensiones", "Vistas"),
    Shortcut("<Control-Shift-Z>", "nano_agent", "Nano-Agent", "Vistas"),
    Shortcut("<Control-space>", "jedi_completion", "Autocompletado Python (Jedi)", "IA"),
    Shortcut("<Control-Shift-space>", "snippet_completion", "Sugerencias de snippets", "IA"),
    Shortcut("<Control-Alt-l>", "ai_completion", "Sugerencia de IA (ghost text)", "IA"),
    Shortcut("<Control-Return>", "git_commit", "Confirmar cambios (Git)", "Git"),
    Shortcut("View → Toggle Terminal", "toggle_terminal", "Alternar terminal (menú View)", "Vistas"),
    Shortcut("<Control-l>", "clear_terminal", "Limpiar pantalla del terminal", "Terminal", "terminal"),
    Shortcut("<Tab>", "accept_completion", "Aceptar sugerencia / siguiente placeholder", "IA", "popup"),
    Shortcut("<Return>", "accept_completion_enter", "Aceptar sugerencia", "IA", "popup"),
    Shortcut("<Escape>", "close_popup", "Cerrar popup / limpiar placeholders", "IA", "popup"),
    Shortcut("<Control-Button-1>", "goto_definition_click", "Ir a definición (Ctrl+Clic)", "Navegación"),
    Shortcut("<Control-d>", "duplicate_line", "Duplicar línea", "Edición", "editor"),
    Shortcut("<Control-Shift-K>", "delete_line", "Eliminar línea", "Edición", "editor"),
    Shortcut("<Alt-Up>", "move_line_up", "Mover línea arriba", "Edición", "editor"),
    Shortcut("<Alt-Down>", "move_line_down", "Mover línea abajo", "Edición", "editor"),
    Shortcut("<Control-Shift-Up>", "copy_line_up", "Copiar línea arriba", "Edición", "editor"),
    Shortcut("<Control-Shift-Down>", "copy_line_down", "Copiar línea abajo", "Edición", "editor"),
    Shortcut("<Control-Alt-Return>", "insert_line_below", "Insertar línea debajo", "Edición", "editor"),
    Shortcut("<Control-Shift-Return>", "insert_line_above", "Insertar línea arriba", "Edición", "editor"),
    Shortcut("<Control-slash>", "toggle_comment", "Comentar/descomentar línea", "Edición", "editor"),
    Shortcut("<Shift-Tab>", "outdent", "Desindentar selección", "Edición", "editor"),
    Shortcut("<Control-z>", "undo", "Deshacer", "Edición", "editor"),
    Shortcut("<Control-y>", "redo", "Rehacer", "Edición", "editor"),
)


def duplicates() -> list[str]:
    """Bindings duplicados dentro de un mismo ámbito (deben ser ninguno).

    Se normaliza a minúsculas para detectar variantes como ``<Control-L>``
    frente a ``<Control-l>``, que son la misma tecla en Tkinter. Ámbitos
    distintos (editor terminal popup) pueden compartir tecla legítimamente.
    """
    counts = Counter((item.scope, item.binding.lower()) for item in SHORTCUTS)
    return sorted(
        binding for (scope, binding), count in counts.items() if count > 1
    )


def binding_for(action: str) -> str | None:
    """Devuelve el binding de una acción, o ``None`` si no existe."""
    for item in SHORTCUTS:
        if item.action == action:
            return item.binding
    return None


def _display(binding: str) -> str:
    for prefix, label in (
        ("<Control-Shift-", "Ctrl+Shift+"),
        ("<Control-Alt-", "Ctrl+Alt+"),
        ("<Control-", "Ctrl+"),
    ):
        if binding.startswith(prefix):
            tail = binding[len(prefix):-1]
            named = {
                "comma": ",",
                "return": "Return",
                "space": "Space",
                "grave": "`",
                "button-1": "Click",
            }.get(tail.lower())
            return label + (named or (tail.upper() if len(tail) == 1 else tail))
    return binding.strip("<>")


def format_help() -> str:
    """Texto legible para la ventana *Shortcuts*, agrupado por sección."""
    lines: list[str] = []
    groups: dict[str, list[Shortcut]] = {}
    for item in SHORTCUTS:
        groups.setdefault(item.group, []).append(item)
    for group, items in groups.items():
        lines.append(f"{group}:")
        lines.append("")
        for item in items:
            lines.append(f"{_display(item.binding)} - {item.description}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"
