"""Visor de artefactos del agente."""
import os
import tkinter as tk
from pathlib import Path
from tkinter import ttk

import customtkinter as ctk

from ai.artifacts import load_artifacts
from event_bus import Events, event_bus


class ArtifactViewer(ctk.CTkToplevel):
    def __init__(self, master, workspace_root=None):
        super().__init__(master)
        self.title("Artefactos del agente")
        self.geometry("880x600")
        self.transient(master.winfo_toplevel())
        self.workspace_root = Path(workspace_root or os.getcwd())
        self._items = {}

        toolbar = ctk.CTkFrame(self, fg_color="transparent")
        toolbar.pack(fill="x", padx=10, pady=8)
        ctk.CTkButton(toolbar, text="Refrescar", width=90, command=self.refresh).pack(side="left", padx=3)
        ctk.CTkButton(
            toolbar,
            text="Abrir en editor",
            width=130,
            command=self._open_selected,
        ).pack(side="left", padx=3)

        self.status = ctk.CTkLabel(self, text="", anchor="w", font=("Segoe UI", 10))
        self.status.pack(fill="x", padx=12)

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=10, pady=8)
        body.grid_columnconfigure(0, weight=1)
        body.grid_columnconfigure(1, weight=2)

        self.tree = ttk.Treeview(
            body,
            columns=("archivo", "resumen", "fecha"),
            show="headings",
            height=18,
        )
        self.tree.heading("archivo", text="Archivo")
        self.tree.heading("resumen", text="Resumen")
        self.tree.heading("fecha", text="Actualizado")
        self.tree.column("archivo", width=190)
        self.tree.column("resumen", width=360)
        self.tree.column("fecha", width=140)
        self.tree.grid(row=0, column=0, sticky="nsew")
        self.tree.bind("<<TreeviewSelect>>", self._on_select)

        self.preview = ctk.CTkTextbox(body, font=("Consolas", 11), wrap="word")
        self.preview.grid(row=0, column=1, sticky="nsew", padx=(10, 0))

        self.refresh()

    def refresh(self):
        self.tree.delete(*self.tree.get_children(""))
        self._items.clear()
        for artifact in load_artifacts(self.workspace_root):
            item_id = self.tree.insert(
                "",
                "end",
                values=(artifact.name, artifact.summary, artifact.modified),
            )
            self._items[item_id] = artifact
        count = len(self._items)
        self.status.configure(text=f"{count} artefactos · workspace: {self.workspace_root}")
        self.preview.delete("1.0", "end")
        if self._items:
            first = next(iter(self.tree.get_children("")))
            self.tree.selection_set(first)
            self._on_select()

    def _selected(self):
        selection = self.tree.selection()
        if not selection:
            return None
        return self._items.get(selection[0])

    def _on_select(self, _event=None):
        artifact = self._selected()
        self.preview.delete("1.0", "end")
        if artifact:
            self.preview.insert("1.0", artifact.text)

    def _open_selected(self):
        artifact = self._selected()
        if artifact:
            event_bus.emit(Events.FILE_OPEN_REQUEST, str(artifact.path))
