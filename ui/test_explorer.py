"""Explorador de tests con resultados en vivo."""
import os
from tkinter import ttk

import customtkinter as ctk

from core.testing import ERROR, FAILED, PASSED, SKIPPED, TestRunner
from core.testing.test_runner import DiscoveredTest


def group_tests(tests: list[DiscoveredTest]) -> dict[str, dict[str, list[DiscoveredTest]]]:
    """Agrupar los tests descubiertos por fichero y clase."""
    grouped: dict[str, dict[str, list[DiscoveredTest]]] = {}
    for test in tests:
        grouped.setdefault(test.file, {}).setdefault(test.class_name, []).append(test)
    return grouped


class TestExplorer(ctk.CTkFrame):
    """Panel que muestra el árbol de tests y los resultados de cada ejecución."""

    def __init__(self, master, app=None, runner=None):
        super().__init__(master, fg_color=("#F3F3F3", "#252526"), corner_radius=0)
        self.app = app
        self.runner = runner or TestRunner(root_dir=os.getcwd())
        self.runner.add_listener(self._on_runner_event)
        self._items: dict[str, str] = {}

        header = ctk.CTkFrame(self, height=35, fg_color=("#E8E8E8", "#2D2D2D"), corner_radius=0)
        header.pack(fill="x")
        header.pack_propagate(False)
        ctk.CTkLabel(
            header, text="TEST EXPLORER", font=("Segoe UI", 11, "bold"),
            text_color=("#383838", "#CCCCCC"),
        ).pack(side="left", padx=10, pady=8)

        toolbar = ctk.CTkFrame(self, fg_color="transparent")
        toolbar.pack(fill="x", padx=6, pady=4)
        ctk.CTkButton(toolbar, text="Refrescar", width=80, command=self.refresh).pack(side="left", padx=2)
        ctk.CTkButton(toolbar, text="Run all", width=70, command=self.run_all).pack(side="left", padx=2)
        ctk.CTkButton(toolbar, text="Run selected", width=95, command=self.run_selected).pack(side="left", padx=2)
        ctk.CTkButton(toolbar, text="Stop", width=50, command=self.runner.cancel).pack(side="left", padx=2)

        self.tree = ttk.Treeview(self, show="tree", selectmode="browse")
        self.tree.pack(fill="both", expand=True, padx=6, pady=2)
        self.tree.tag_configure("passed", foreground="#2E7D32")
        self.tree.tag_configure("failed", foreground="#C62828")
        self.tree.tag_configure("skipped", foreground="#F9A825")

        self.status = ctk.CTkLabel(
            self, text="Sin ejecuciones", anchor="w", font=("Segoe UI", 10)
        )
        self.status.pack(fill="x", padx=8, pady=6)

        self.refresh()

    def refresh(self):
        self.tree.delete(*self.tree.get_children(""))
        self._items.clear()
        for file_name, classes in group_tests(self.runner.discover()).items():
            file_id = self.tree.insert("", "end", text=file_name, values=[file_name], open=True)
            for class_name, tests in classes.items():
                parent = file_id
                if class_name:
                    parent = self.tree.insert(file_id, "end", text=class_name, values=[class_name], open=True)
                for test in tests:
                    item = self.tree.insert(
                        parent, "end", text=test.name,
                        values=[test.node_id, test.line],
                    )
                    self._items[test.node_id] = item

    def run_all(self):
        if not self.runner.run_async():
            self.status.configure(text="Ya hay una ejecución en curso")

    def run_selected(self):
        selection = self.tree.selection()
        if not selection:
            self.run_all()
            return
        values = self.tree.item(selection[0], "values")
        target = values[0] if values else None
        if not self.runner.run_async(target):
            self.status.configure(text="Ya hay una ejecución en curso")

    def _on_runner_event(self, event, payload):
        self.after(0, lambda: self._handle_event(event, payload))

    def _handle_event(self, event, payload):
        if event == "started":
            self.status.configure(text="Ejecutando tests...")
            for item in self._items.values():
                self.tree.item(item, tags=())
            return
        if event == "result":
            node_id = getattr(payload, "node_id", "")
            item = self._items.get(node_id)
            if item is None:
                return
            status = getattr(payload, "status", "")
            tags = ()
            if status == PASSED:
                tags = ("passed",)
            elif status in (FAILED, ERROR):
                tags = ("failed",)
            elif status == SKIPPED:
                tags = ("skipped",)
            self.tree.item(item, text=f"{status.upper()}: {self.tree.item(item, 'text')}", tags=tags)
            return
        if event == "finished":
            summary = payload
            self.status.configure(
                text=f"{summary.total} tests · {summary.passed} pasados · {summary.failed} fallidos"
            )

    def destroy(self):
        self.runner.remove_listener(self._on_runner_event)
        super().destroy()
