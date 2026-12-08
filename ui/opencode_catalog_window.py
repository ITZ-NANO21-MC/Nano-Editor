"""Ventana de selección manual del catálogo de OpenCode."""
import os
import tkinter as tk
from pathlib import Path
from tkinter import ttk

import customtkinter as ctk

from ai.opencode_catalog import OpenCodeCatalog, load_selection, save_selection


class OpenCodeCatalogWindow(ctk.CTkToplevel):
    def __init__(self, master, workspace_root=None):
        super().__init__(master)
        self.title("Catálogo de OpenCode")
        self.geometry("820x560")
        self.transient(master.winfo_toplevel())
        self.workspace_root = Path(workspace_root or os.getcwd())
        self.catalog = OpenCodeCatalog(self.workspace_root)
        self._items = {}
        self._refreshing = False

        toolbar = ctk.CTkFrame(self, fg_color="transparent")
        toolbar.pack(fill="x", padx=10, pady=8)
        ctk.CTkButton(toolbar, text="Refrescar", width=90, command=self.refresh).pack(side="left", padx=3)
        ctk.CTkButton(toolbar, text="Activar", width=90, command=lambda: self._toggle(True)).pack(side="left", padx=3)
        ctk.CTkButton(toolbar, text="Desactivar", width=105, command=lambda: self._toggle(False)).pack(side="left", padx=3)

        self.status = ctk.CTkLabel(self, text="", anchor="w", font=("Segoe UI", 10))
        self.status.pack(fill="x", padx=12)

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=10, pady=8)
        self.tree = ttk.Treeview(
            body,
            columns=("tipo", "nombre", "origen", "activo"),
            show="headings",
            selectmode="extended",
            height=20,
        )
        for key, label, width in (
            ("tipo", "Tipo", 110),
            ("nombre", "Nombre", 260),
            ("origen", "Origen", 120),
            ("activo", "Activo", 70),
        ):
            self.tree.heading(key, text=label)
            self.tree.column(key, width=width)
        self.tree.pack(fill="both", expand=True)
        self.refresh()

    def refresh(self):
        if self._refreshing:
            return
        self._refreshing = True
        try:
            self.catalog.refresh()
            self.tree.delete(*self.tree.get_children(""))
            self._items.clear()
            selection = load_selection(self.workspace_root)
            for item in self.catalog.items:
                active = "✓" if item.name in selection.get(item.kind, []) else ""
                item_id = self.tree.insert(
                    "",
                    "end",
                    values=(item.kind, item.name, item.source, active),
                )
                self._items[item_id] = item
            self.status.configure(
                text=f"{len(self._items)} entradas · selección guardada en .nano/opencode_selection.json"
            )
        finally:
            self._refreshing = False

    def _toggle(self, enabled: bool):
        selection = load_selection(self.workspace_root)
        for item_id in self.tree.selection():
            item = self._items.get(item_id)
            if item is None:
                continue
            names = selection.setdefault(item.kind, [])
            if enabled and item.name not in names:
                names.append(item.name)
            elif not enabled and item.name in names:
                names.remove(item.name)
        save_selection(self.workspace_root, selection)
        self.refresh()
