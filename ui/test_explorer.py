"""Explorador de tests con resultados en vivo."""
import os
import queue
import threading
import tkinter as tk
from datetime import datetime
from tkinter import ttk

import customtkinter as ctk

from core.testing import ERROR, FAILED, PASSED, SKIPPED, TestRunner
from core.testing.test_runner import DiscoveredTest
from event_bus import Events, event_bus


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
        self._destroyed = False
        self._generation = 0
        self._refresh_queue: queue.Queue = queue.Queue()
        self.runner = runner or TestRunner(root_dir=os.getcwd())
        self.runner.add_listener(self._on_runner_event)
        self._items: dict[str, str] = {}
        event_bus.subscribe(Events.WORKSPACE_CHANGED, self._on_workspace_changed)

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
        ctk.CTkButton(toolbar, text="Stop", width=50, command=self.stop).pack(side="left", padx=2)
        ctk.CTkButton(toolbar, text="Historial", width=75, command=self.show_history).pack(side="left", padx=2)

        self.history_var = ctk.StringVar(value="")
        self.history_menu = ctk.CTkComboBox(
            toolbar, values=[], variable=self.history_var,
            command=self._on_history_selected, state="readonly", width=190,
        )
        self.history_menu.pack(side="left", padx=2)
        self._history_entries: list[dict] = []

        self.tree = ttk.Treeview(self, show="tree", selectmode="browse")
        self.tree.pack(fill="both", expand=True, padx=6, pady=2)
        self.tree.tag_configure("passed", foreground="#2E7D32")
        self.tree.tag_configure("failed", foreground="#C62828")
        self.tree.tag_configure("skipped", foreground="#F9A825")

        self.status = ctk.CTkLabel(
            self, text="Sin ejecuciones", anchor="w", font=("Segoe UI", 10)
        )
        self.status.pack(fill="x", padx=8, pady=6)

        history = getattr(self.runner, "history", None)
        entries = history.load_history(limit=10) if history else []
        self._apply_refresh(
            group_tests(self.runner.discover()), entries, self._generation, self.runner
        )
        self._poll_refresh()

    def _poll_refresh(self):
        """Drena en el hilo de Tk los resultados calculados en segundo plano."""
        if self._destroyed:
            return
        try:
            while True:
                grouped, entries, generation, runner = self._refresh_queue.get_nowait()
                self._apply_refresh(grouped, entries, generation, runner)
        except queue.Empty:
            pass
        try:
            self.after(50, self._poll_refresh)
        except (tk.TclError, RuntimeError):
            pass

    def _on_workspace_changed(self, folders):
        if self._destroyed:
            return
        try:
            if not self.winfo_exists():
                return
        except tk.TclError:
            return

        # Invalida callbacks `after` ya encolados y cancela ejecuciones del root anterior.
        self._generation += 1
        if self.runner is not None:
            try:
                self.runner.cancel()
                self.runner.remove_listener(self._on_runner_event)
            except Exception:
                pass

        root = None
        if isinstance(folders, (list, tuple)):
            root = next((folder for folder in folders if folder), None)

        if root:
            self.runner = TestRunner(
                root_dir=root,
                history_dir=os.path.join(root, ".nano", "testing"),
            )
            self.runner.add_listener(self._on_runner_event)
        else:
            self.runner = None

        if self.app is not None and hasattr(self.app, "test_runner"):
            self.app.test_runner = self.runner

        self.status.configure(text="Sin ejecuciones")
        self.refresh()

    def refresh(self):
        """Descubre tests e historial en segundo plano y aplica en el hilo de Tk."""
        generation = self._generation
        runner = self.runner
        if runner is None:
            self._apply_refresh({}, [], generation, runner)
            return

        def _compute():
            try:
                grouped = group_tests(runner.discover())
            except Exception:
                grouped = {}
            history = getattr(runner, "history", None)
            entries = history.load_history(limit=10) if history else []
            self._refresh_queue.put((grouped, entries, generation, runner))

        threading.Thread(target=_compute, daemon=True).start()

    def _apply_refresh(self, grouped, history_entries, generation, runner):
        if self._destroyed or generation != self._generation:
            return
        try:
            if not self.winfo_exists():
                return
        except tk.TclError:
            return

        self.tree.delete(*self.tree.get_children(""))
        self._items.clear()
        if runner is None:
            self.status.configure(text="Sin workspace activo")
        else:
            for file_name, classes in grouped.items():
                file_id = self.tree.insert("", "end", text=file_name, values=[file_name], open=True)
                for class_name, tests in classes.items():
                    parent = file_id
                    if class_name:
                        parent = self.tree.insert(
                            file_id, "end", text=class_name, values=[class_name], open=True
                        )
                    for test in tests:
                        item = self.tree.insert(
                            parent, "end", text=test.name,
                            values=[test.node_id, test.line],
                        )
                        self._items[test.node_id] = item

        self._history_entries = history_entries
        labels = [self._history_label(entry, index) for index, entry in enumerate(history_entries, 1)]
        self.history_menu.configure(values=labels)
        self.history_var.set(labels[0] if labels else "")

    def run_all(self):
        if self.runner is None:
            self.status.configure(text="Sin workspace activo")
            return
        if not self.runner.run_async():
            self.status.configure(text="Ya hay una ejecución en curso")

    def run_selected(self):
        if self.runner is None:
            self.status.configure(text="Sin workspace activo")
            return
        selection = self.tree.selection()
        if not selection:
            self.run_all()
            return
        values = self.tree.item(selection[0], "values")
        target = values[0] if values else None
        if not self.runner.run_async(target):
            self.status.configure(text="Ya hay una ejecución en curso")

    def stop(self):
        if self.runner is not None:
            self.runner.cancel()

    def _on_runner_event(self, event, payload):
        if self._destroyed:
            return
        generation = self._generation
        try:
            if not self.winfo_exists():
                return
            self.after(0, lambda: self._handle_event(event, payload, generation))
        except tk.TclError:
            pass

    def _handle_event(self, event, payload, generation):
        if self._destroyed or generation != self._generation:
            return
        try:
            if not self.winfo_exists():
                return
        except tk.TclError:
            return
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

    @staticmethod
    def _history_label(entry: dict, index: int) -> str:
        counts = entry.get("counts", {})
        passed = counts.get("passed", 0)
        failed = counts.get("failed", 0) + counts.get("error", 0)
        total = len(entry.get("results", []))
        started = entry.get("started_at", 0)
        try:
            moment = datetime.fromtimestamp(float(started)).strftime("%H:%M")
        except (TypeError, ValueError, OSError):
            moment = "--:--"
        return f"#{index} {moment} · {passed}/{total} OK · {failed} fallos"

    def refresh_history(self) -> list[str]:
        history = getattr(self.runner, "history", None)
        entries = history.load_history(limit=10) if history else []
        self._history_entries = entries
        labels = [self._history_label(entry, index) for index, entry in enumerate(entries, 1)]
        self.history_menu.configure(values=labels)
        if labels:
            self.history_var.set(labels[0])
        else:
            self.history_var.set("")
        return labels

    def show_history(self):
        labels = self.refresh_history()
        if labels:
            self._on_history_selected(labels[0])
        else:
            self.status.configure(text="Sin historial de ejecuciones")

    def _on_history_selected(self, choice):
        labels = [self._history_label(entry, index) for index, entry in enumerate(self._history_entries, 1)]
        if choice not in labels:
            return
        entry = self._history_entries[labels.index(choice)]
        counts = entry.get("counts", {})
        duration = max(0.0, float(entry.get("finished_at", 0)) - float(entry.get("started_at", 0)))
        self.status.configure(
            text=(
                f"Histórico · {counts.get('passed', 0)} pasados · "
                f"{counts.get('failed', 0) + counts.get('error', 0)} fallidos · {duration:.1f}s"
            )
        )

    def destroy(self):
        if self._destroyed:
            return
        self._destroyed = True
        self._generation += 1
        try:
            event_bus.unsubscribe(Events.WORKSPACE_CHANGED, self._on_workspace_changed)
        except Exception:
            pass
        if self.runner is not None:
            try:
                self.runner.cancel()
                self.runner.remove_listener(self._on_runner_event)
            except Exception:
                pass
        super().destroy()
