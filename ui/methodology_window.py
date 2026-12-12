"""Ventana para gestionar skills, comandos y agentes de metodología SDD."""
import os
import tkinter as tk
from pathlib import Path
from tkinter import simpledialog, ttk

import customtkinter as ctk

from ai.sdd_catalog import (
    CatalogItem,
    load_catalog,
    restore_item,
    save_item_content,
    set_item_auto,
)


class MethodologyEditor(ctk.CTkToplevel):
    def __init__(self, master, item: CatalogItem, workspace_root, on_save=None):
        super().__init__(master)
        self.item = item
        self.workspace_root = workspace_root
        self.on_save = on_save
        self.title(f"Editar {item.name}")
        self.geometry("760x620")
        self.transient(master.winfo_toplevel())

        self.text = ctk.CTkTextbox(self, font=("Consolas", 11), wrap="none")
        self.text.pack(fill="both", expand=True, padx=10, pady=10)
        self.text.insert("1.0", item.content)

        buttons = ctk.CTkFrame(self, fg_color="transparent")
        buttons.pack(fill="x", padx=10, pady=(0, 10))
        ctk.CTkButton(buttons, text="Guardar", command=self._save).pack(side="right", padx=5)
        ctk.CTkButton(buttons, text="Cancelar", command=self.destroy).pack(side="right", padx=5)

    def _save(self):
        content = self.text.get("1.0", "end-1c")
        save_item_content(self.item, self.workspace_root, content)
        if self.on_save:
            self.on_save()
        self.destroy()


class MethodologyWindow(ctk.CTkToplevel):
    def __init__(self, master, workspace_root=None):
        super().__init__(master)
        self.title("Metodología del agente")
        self.geometry("900x620")
        self.transient(master.winfo_toplevel())
        self.workspace_root = Path(workspace_root or os.getcwd())
        self._items: dict[str, CatalogItem] = {}

        ctk.CTkLabel(
            self,
            text="El bundle SDD se aplica al agente solo con el backend LiteLLM; OpenCode usa su propio catálogo.",
            font=("Segoe UI", 10),
            anchor="w",
        ).pack(fill="x", padx=12, pady=(8, 0))

        toolbar = ctk.CTkFrame(self, fg_color="transparent")
        toolbar.pack(fill="x", padx=10, pady=8)
        ctk.CTkButton(toolbar, text="Refrescar", width=90, command=self.refresh).pack(side="left", padx=3)
        ctk.CTkButton(toolbar, text="Activar/Desactivar", width=150, command=self._toggle_auto).pack(side="left", padx=3)
        ctk.CTkButton(toolbar, text="Editar", width=80, command=self._edit).pack(side="left", padx=3)
        ctk.CTkButton(toolbar, text="Restaurar", width=95, command=self._restore).pack(side="left", padx=3)
        ctk.CTkButton(toolbar, text="Nuevo comando", width=120, command=self._new_command).pack(side="left", padx=3)

        self.status = ctk.CTkLabel(self, text="", anchor="w", font=("Segoe UI", 10))
        self.status.pack(fill="x", padx=12)

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=10, pady=8)
        body.grid_columnconfigure(0, weight=1)
        body.grid_columnconfigure(1, weight=2)

        self.tree = ttk.Treeview(
            body,
            columns=("tipo", "nombre", "origen", "auto"),
            show="headings",
            height=18,
        )
        self.tree.heading("tipo", text="Tipo")
        self.tree.heading("nombre", text="Nombre")
        self.tree.heading("origen", text="Origen")
        self.tree.heading("auto", text="Auto")
        self.tree.column("tipo", width=100)
        self.tree.column("nombre", width=220)
        self.tree.column("origen", width=90)
        self.tree.column("auto", width=60)
        self.tree.grid(row=0, column=0, sticky="nsew")
        self.tree.bind("<<TreeviewSelect>>", self._on_select)

        self.preview = ctk.CTkTextbox(body, font=("Consolas", 11), wrap="word")
        self.preview.grid(row=0, column=1, sticky="nsew", padx=(10, 0))

        self.refresh()

    def refresh(self):
        self.tree.delete(*self.tree.get_children(""))
        self._items.clear()
        for item in load_catalog(self.workspace_root):
            item_id = self.tree.insert(
                "",
                "end",
                values=(item.kind, item.name, item.source, "sí" if item.auto else "no"),
            )
            self._items[item_id] = item
        self.status.configure(
            text=f"{len(self._items)} elementos · workspace: {self.workspace_root}"
        )
        self.preview.delete("1.0", "end")

    def _selected(self):
        selection = self.tree.selection()
        if not selection:
            return None
        return self._items.get(selection[0])

    def _on_select(self, _event=None):
        item = self._selected()
        self.preview.delete("1.0", "end")
        if item:
            self.preview.insert("1.0", item.content)

    def _toggle_auto(self):
        item = self._selected()
        if not item:
            self.status.configure(text="Selecciona un elemento")
            return
        set_item_auto(item, self.workspace_root, not item.auto)
        self.refresh()
        self.status.configure(text=f"Auto actualizado: {item.name}")

    def _edit(self):
        item = self._selected()
        if not item:
            self.status.configure(text="Selecciona un elemento")
            return
        MethodologyEditor(self, item, self.workspace_root, on_save=self.refresh)

    def _new_command(self):
        name = simpledialog.askstring(
            "Nuevo comando", "Nombre del comando (sin /):", parent=self
        )
        name = str(name or "").strip().lower()
        if not name:
            return
        if not name.replace("-", "_").isalnum():
            self.status.configure(text="Nombre inválido")
            return
        target = self.workspace_root / ".nano" / "commands" / f"{name}.md"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            f"---\nname: {name}\ndescription: Comando personalizado\n---\n# /{name}\n\n$ARGUMENTS\n",
            encoding="utf-8",
        )
        self.refresh()
        self.status.configure(text=f"Comando creado: {target}")

    def _restore(self):
        item = self._selected()
        if not item:
            self.status.configure(text="Selecciona un elemento")
            return
        if restore_item(item, self.workspace_root):
            self.refresh()
            self.status.configure(text=f"Restaurado: {item.name}")
        else:
            self.status.configure(text="No hay copia local para restaurar")
