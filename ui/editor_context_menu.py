"""Menú contextual del editor con clic derecho (T-109)."""
from __future__ import annotations

import tkinter as tk
from typing import Any, Callable


class EditorContextMenu:
    """Menú estándar que reutiliza los callbacks del editor y del agente."""

    def __init__(self, editor: Any) -> None:
        self.editor = editor
        self.menu = tk.Menu(editor, tearoff=0)

        def add(label: str, command: Callable[[], None]) -> None:
            self.menu.add_command(label=label, command=command)

        add("Deshacer", lambda: editor._edit_command("undo"))
        add("Rehacer", lambda: editor._edit_command("redo"))
        self.menu.add_separator()
        text = getattr(editor, "_textbox", editor)
        add("Cortar", lambda: text.event_generate("<<Cut>>"))
        add("Copiar", lambda: text.event_generate("<<Copy>>"))
        add("Pegar", lambda: text.event_generate("<<Paste>>"))
        add("Seleccionar todo", lambda: text.event_generate("<<SelectAll>>"))
        self.menu.add_separator()
        add("Duplicar línea", lambda: editor._edit_command("duplicate"))
        add("Eliminar línea", lambda: editor._edit_command("delete_line"))
        add("Mover línea arriba", lambda: editor._edit_command("move_up"))
        add("Mover línea abajo", lambda: editor._edit_command("move_down"))
        add("Comentar / descomentar", lambda: editor._edit_command("comment"))
        self.menu.add_separator()
        add("Autocompletado (Ctrl+Space)", self._call_editor("show_completions"))
        add("Snippets (Ctrl+Shift+Space)", self._call_editor("show_snippet_completions"))
        add("Ir a definición (F12)", self._call_app("goto_definition"))
        add("Buscar referencias", self._call_app("find_references"))
        add("Renombrar (F2)", self._call_app("show_rename_dialog"))
        add("Extraer método (Ctrl+E)", self._call_app("extract_method"))
        add("Extraer variable (Ctrl+L)", self._call_app("extract_variable"))
        self.menu.add_separator()
        add("Explicar selección", self._call_ai("ai_explain_code"))
        add("Arreglar selección", self._call_ai("ai_fix_errors"))
        add("Generar docstring", self._call_ai("ai_generate_docstring"))

    def _call_editor(self, name: str) -> Callable[[], None]:
        def command() -> None:
            callback = getattr(self.editor, name, None)
            if callback:
                callback()
        return command

    _ALIASES = {
        "goto_definition": "handle_goto_definition",
    }

    def _call_on_app(self, name: str) -> Callable[[], None]:
        def command() -> None:
            app = self.editor.winfo_toplevel()
            callback = getattr(app, self._ALIASES.get(name, name), None)
            if callback:
                callback()
        return command

    _call_app = _call_on_app
    _call_ai = _call_on_app

    def show(self, x: int, y: int) -> None:
        try:
            self.menu.tk_popup(x, y)
        finally:
            self.menu.grab_release()

    def destroy(self) -> None:
        try:
            self.menu.destroy()
        except tk.TclError:
            pass
