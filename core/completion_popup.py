import customtkinter
import tkinter

from core.prefix_replacement import replace_current_prefix


class CompletionPopup(customtkinter.CTkToplevel):
    def __init__(self, master, text_widget, completions, **kwargs):
        super().__init__(master, **kwargs)
        self.text_widget = text_widget
        self.completions = list(completions)
        self._all_completions = list(completions)
        self.overrideredirect(True)  # Remove window decorations

        # Use hardcoded, generally acceptable colors for compatibility
        bg_color = "gray20" if customtkinter.get_appearance_mode() == "Dark" else "gray90"
        fg_color = "white" if customtkinter.get_appearance_mode() == "Dark" else "black"
        select_bg_color = "#3B8ED0"  # A common blue for selection
        select_fg_color = "white"

        self.listbox = tkinter.Listbox(self,
                                       bg=bg_color,
                                       fg=fg_color,
                                       selectbackground=select_bg_color,
                                       selectforeground=select_fg_color,
                                       highlightthickness=0,
                                       borderwidth=0)
        self.listbox.pack(fill="both", expand=True)
        self.listbox.bind("<Escape>", self._on_escape)
        self.listbox.bind("<Tab>", self._on_confirm_key)
        self.listbox.bind("<Return>", self._on_confirm_key)

        for comp in self.completions:
            self.listbox.insert("end", comp.name)

        self.transient(master)  # Make it appear on top of the main window
        self.withdraw()  # Hide it initially

    def show(self):
        if not self.completions:
            return

        # Get cursor position
        bbox = self.text_widget.bbox(customtkinter.INSERT)
        if not bbox:
            return

        x = self.text_widget.winfo_rootx() + bbox[0]
        y = self.text_widget.winfo_rooty() + bbox[1] + bbox[3]  # bbox[3] is height

        self.geometry(f"+{x}+{y}")
        self.deiconify()  # Show the window
        if not self.listbox.curselection():
            self.listbox.selection_set(0)  # Select first item
        # El foco se mantiene en el editor: las teclas imprimibles deben seguir
        # escribiendo en él y sus bindings Esc/Tab/Return gestionan el popup.

    def hide(self):
        """Hide the popup window."""
        self.withdraw()

    def _clear_owner(self) -> None:
        if getattr(self.text_widget, "completion_popup", None) is self:
            self.text_widget.completion_popup = None

    def _on_escape(self, event=None):
        """Cerrar el popup sin insertar y devolver el foco al editor."""
        self.hide()
        self._clear_owner()
        self.text_widget.focus_set()
        return "break"

    def _on_confirm_key(self, event=None):
        """Aceptar la sugerencia desde el propio popup."""
        self.confirm_selection()
        self._clear_owner()
        return "break"

    def confirm_selection(self):
        """Confirm the current selection and insert it into the text widget."""
        if not self.listbox.curselection():
            self.hide()
            return

        try:
            selected_index = self.listbox.curselection()[0]
            
            if selected_index >= len(self.completions):
                return
            
            selected_completion = self.completions[selected_index].name
            replace_current_prefix(self.text_widget, selected_completion)
            
        except (IndexError, ValueError, AttributeError, tkinter.TclError):
            pass  # Silently fail
        finally:
            self.hide()
            self.text_widget.focus_set()

    def filter(self, prefix: str) -> bool:
        """Re-filtrar sugerencias mientras se escribe (estilo VS Code)."""
        prefix = prefix.lower()
        selected = self.listbox.curselection()
        current = selected[0] if selected else None
        self.completions = [
            comp for comp in self._all_completions
            if str(getattr(comp, "name", "")).lower().startswith(prefix)
        ]
        self.listbox.delete(0, "end")
        for comp in self.completions:
            self.listbox.insert("end", comp.name)
        if self.completions:
            index = current if current is not None and current < len(self.completions) else 0
            self.listbox.selection_set(index)
        return bool(self.completions)

    def move_selection(self, direction: int):
        """Move listbox selection up (-1) or down (1)."""
        current_selection = self.listbox.curselection()
        list_size = self.listbox.size()
        
        if not list_size:
            return
        
        if current_selection:
            current_index = current_selection[0]
            new_index = (current_index + direction) % list_size
        else:
            new_index = 0 if direction > 0 else list_size - 1
            
        self.listbox.selection_clear(0, "end")
        self.listbox.selection_set(new_index)
        self.listbox.see(new_index)
