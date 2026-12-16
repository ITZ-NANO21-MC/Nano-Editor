"""Menú contextual del editor con clic derecho (T-109/T-111/T-112).

``tk.Menu`` no soporta scrollbar, así que los menús largos se paginan con
entradas «▲ Anterior» / «▼ Más opciones» y se puede pasar de página con la
rueda del ratón. El menú se oculta con clic izquierdo/derecho, Esc o al
abrir otro menú.
"""
from __future__ import annotations

import tkinter as tk
import weakref
from typing import Any, Callable

PAGE_SIZE = 13
_NAV_PREV = "▲ Anterior"
_NAV_NEXT = "▼ Más opciones"

# Un único conjunto de bindings por toplevel y una referencia débil al menú
# activo, para no acumular handlers cada vez que se abre el contextual.
_ACTIVE: dict[Any, weakref.ReferenceType] = {}
_BOUND: set[Any] = set()


def _on_root_event(event: Any) -> None:
    """Cerrar el menú activo al pulsar fuera de él (T-112)."""
    try:
        toplevel = event.widget.winfo_toplevel()
    except Exception:
        return
    ref = _ACTIVE.get(toplevel)
    menu = ref() if ref is not None else None
    if menu is None or menu.hidden:
        return
    if event.widget is menu.menu:
        return
    menu.hide()


def _ensure_bound(toplevel: Any) -> None:
    if toplevel in _BOUND:
        return
    for sequence in ("<Button-1>", "<Button-3>", "<Escape>"):
        toplevel.bind(sequence, _on_root_event, add="+")
    _BOUND.add(toplevel)


class EditorContextMenu:
    """Menú estándar que reutiliza los callbacks del editor y del agente."""

    def __init__(self, editor: Any, page: int = 0, on_repage=None) -> None:
        self.editor = editor
        self.menu = tk.Menu(editor, tearoff=0)
        self._entries: list[tuple] = []
        self._page = page
        self._x: int | None = None
        self._y: int | None = None
        self.hidden = True
        self.on_repage = on_repage
        self._destroy_after: str | None = None

        def add(label: str, command: Callable[[], None]) -> None:
            self._entries.append(("cmd", label, command))

        def separator() -> None:
            self._entries.append(("sep",))

        add("Deshacer", lambda: editor._edit_command("undo"))
        add("Rehacer", lambda: editor._edit_command("redo"))
        separator()
        text = getattr(editor, "_textbox", editor)
        add("Cortar", lambda: text.event_generate("<<Cut>>"))
        add("Copiar", lambda: text.event_generate("<<Copy>>"))
        add("Pegar", lambda: text.event_generate("<<Paste>>"))
        add("Seleccionar todo", lambda: text.event_generate("<<SelectAll>>"))
        separator()
        add("Duplicar línea", lambda: editor._edit_command("duplicate"))
        add("Eliminar línea", lambda: editor._edit_command("delete_line"))
        add("Mover línea arriba", lambda: editor._edit_command("move_up"))
        add("Mover línea abajo", lambda: editor._edit_command("move_down"))
        add("Copiar línea arriba", lambda: editor._edit_command("copy_up"))
        add("Copiar línea abajo", lambda: editor._edit_command("copy_down"))
        add("Comentar / descomentar", lambda: editor._edit_command("comment"))
        add("Indentar", lambda: editor._edit_command("indent"))
        add("Desindentar", lambda: editor._edit_command("outdent"))
        separator()
        add("Autocompletado (Ctrl+Space)", self._call_editor("show_completions"))
        add("Snippets (Ctrl+Shift+Space)", self._call_editor("show_snippet_completions"))
        add("Ir a definición (F12)", self._call_app("goto_definition"))
        add("Buscar referencias", self._call_app("find_references"))
        add("Renombrar (F2)", self._call_app("show_rename_dialog"))
        add("Extraer método (Ctrl+E)", self._call_app("extract_method"))
        add("Extraer variable (Ctrl+L)", self._call_app("extract_variable"))
        separator()
        add("Explicar selección", self._call_ai("ai_explain_code"))
        add("Arreglar selección", self._call_ai("ai_fix_errors"))
        add("Generar docstring", self._call_ai("ai_generate_docstring"))

        self.menu.bind("<Unmap>", lambda event: self._on_unmap())
        self.menu.bind("<Button-4>", lambda event: self._go(-1))  # Linux scroll up
        self.menu.bind("<Button-5>", lambda event: self._go(1))  # Linux scroll down
        self.menu.bind("<MouseWheel>", lambda event: self._on_wheel(event))
        self._build_page()

    # -- navegación (T-111) -------------------------------------------------
    def _command_entries(self) -> list[tuple]:
        return [entry for entry in self._entries if entry[0] == "cmd"]

    def _page_count(self) -> int:
        return max(1, (len(self._command_entries()) + PAGE_SIZE - 1) // PAGE_SIZE)

    def all_labels(self) -> list[str]:
        """Todas las etiquetas, estén o no en la página visible."""
        return [entry[1] for entry in self._command_entries()]

    def all_commands(self) -> list[tuple[str, Callable[[], None]]]:
        """Todas las entradas, para invocarlas sin depender de la página."""
        return [(entry[1], entry[2]) for entry in self._command_entries()]

    def _build_page(self) -> None:
        self.menu.delete(0, "end")
        pages = self._page_count()
        self._page = max(0, min(self._page, pages - 1))
        start = self._page * PAGE_SIZE
        end = start + PAGE_SIZE
        added = 0
        seen = -1
        pending_separator = False

        for entry in self._entries:
            if entry[0] == "sep":
                pending_separator = True
                continue
            seen += 1
            if seen < start:
                continue
            if seen >= end:
                break
            if pending_separator and added:
                self.menu.add_separator()
                added += 1
            pending_separator = False
            self.menu.add_command(label=entry[1], command=entry[2])
            added += 1

        if pages > 1:
            self.menu.add_separator()
            if self._page > 0:
                self.menu.add_command(label=_NAV_PREV, command=lambda: self._go(-1))
            if self._page < pages - 1:
                self.menu.add_command(label=_NAV_NEXT, command=lambda: self._go(1))
            self.menu.add_command(
                label=f"Página {self._page + 1}/{pages}", state="disabled"
            )

    def _go(self, delta: int) -> None:
        target = (self._page + delta) % self._page_count()
        callback = self.on_repage
        if callback is not None and self._x is not None and self._y is not None:
            # En producción el editor cierra este menú y abre uno nuevo en la
            # página destino: evita re-postear un widget que Tk ya despublicó.
            x, y = self._x, self._y
            self.editor.after(0, lambda: callback(x, y, target))
            return
        self._page = target
        self._build_page()

    def _on_wheel(self, event: Any) -> None:
        self._go(-1 if getattr(event, "delta", 0) > 0 else 1)

    # -- callbacks ----------------------------------------------------------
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

    # -- ciclo de vida (T-112) ---------------------------------------------
    def show(self, x: int, y: int) -> None:
        self._x, self._y = x, y
        self.hidden = False
        toplevel = self._toplevel()
        if toplevel is None:
            return
        _ACTIVE[toplevel] = weakref.ref(self)
        self.editor.context_menu = self
        _ensure_bound(toplevel)
        self.menu.tk_popup(x, y)
        self.menu.grab_release()

    def _on_unmap(self) -> None:
        """Tk despublicó el menú (Esc, clic fuera o una entrada): cerrarlo."""
        if self.hidden:
            return
        self.hidden = True
        self._clear_owner()
        self._schedule_destroy()

    def _toplevel(self):
        try:
            return self.editor.winfo_toplevel()
        except tk.TclError:
            return None

    def _clear_owner(self) -> None:
        if getattr(self.editor, "context_menu", None) is self:
            self.editor.context_menu = None
        toplevel = self._toplevel()
        if toplevel is None:
            return
        ref = _ACTIVE.get(toplevel)
        if ref is not None and ref() is self:
            _ACTIVE.pop(toplevel, None)

    def _schedule_destroy(self) -> None:
        """Destruir el menú fuera del despacho de eventos de Tk."""
        if self._destroy_after is not None:
            return
        try:
            self._destroy_after = self.editor.after(0, self._destroy_after_cb)
        except Exception:
            self._destroy_menu()

    def _destroy_after_cb(self) -> None:
        self._destroy_after = None
        self._destroy_menu()

    def _destroy_menu(self) -> None:
        if self._destroy_after is not None:
            try:
                self.editor.after_cancel(self._destroy_after)
            except Exception:
                pass
            self._destroy_after = None
        try:
            self.menu.destroy()
        except tk.TclError:
            pass

    def hide(self) -> None:
        self.hidden = True
        self._clear_owner()
        try:
            self.menu.unpost()
        except tk.TclError:
            pass
        self._schedule_destroy()

    def destroy(self) -> None:
        self.hide()
        self._destroy_menu()
