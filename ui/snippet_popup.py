"""Popup de sugerencias de snippets."""
import customtkinter as ctk
import tkinter as tk
from typing import Optional

from core.snippets.snippet_manager import Snippet


class SnippetPopup(ctk.CTkToplevel):
    def __init__(self, master, text_widget, snippets: list[Snippet], **kwargs):
        super().__init__(master, **kwargs)
        self.text_widget = text_widget
        self.snippets = snippets
        self.overrideredirect(True)

        dark = ctk.get_appearance_mode().lower() == "dark"
        bg_color = "#2B2B2B" if dark else "#F3F3F3"
        fg_color = "#CCCCCC" if dark else "#333333"

        self.listbox = tk.Listbox(
            self,
            bg=bg_color,
            fg=fg_color,
            selectbackground="#3B8ED0",
            selectforeground="#FFFFFF",
            font=("monospace", 11),
            height=8,
            width=50,
            borderwidth=0,
            highlightthickness=0,
        )
        self.listbox.pack(fill="both", expand=True)

        for snippet in snippets:
            label = snippet.prefix
            if snippet.description:
                label = f"{label}  -  {snippet.description}"
            self.listbox.insert("end", label)

        self.transient(master)
        self.withdraw()

    def show(self) -> None:
        if not self.snippets:
            return
        bbox = self.text_widget.bbox(ctk.INSERT)
        if not bbox:
            return

        x = self.text_widget.winfo_rootx() + bbox[0]
        y = self.text_widget.winfo_rooty() + bbox[1] + bbox[3]
        self.geometry(f"+{x}+{y}")
        self.deiconify()
        self.listbox.selection_set(0)
        self.listbox.focus_set()

    def hide(self) -> None:
        self.withdraw()

    def move_selection(self, direction: int) -> None:
        size = self.listbox.size()
        if not size:
            return
        selection = self.listbox.curselection()
        if selection:
            current = selection[0]
            new_index = (current + direction) % size
        else:
            new_index = 0 if direction > 0 else size - 1
        self.listbox.selection_clear(0, "end")
        self.listbox.selection_set(new_index)
        self.listbox.see(new_index)

    def confirm_selection(self) -> Optional[Snippet]:
        selection = self.listbox.curselection()
        if not selection:
            self.hide()
            return None
        index = selection[0]
        if index >= len(self.snippets):
            self.hide()
            return None
        snippet = self.snippets[index]
        self.hide()
        return snippet
