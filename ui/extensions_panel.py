"""Panel de gestión de extensiones."""
from tkinter import filedialog, messagebox

import customtkinter as ctk

from event_bus import Events, event_bus
from plugins.theme_importer import apply_theme, parse_vscode_theme


class ExtensionsPanel(ctk.CTkFrame):
    """Lista los plugins disponibles y permite activarlos o desactivarlos."""

    def __init__(self, master, app=None):
        super().__init__(master, fg_color=("#F3F3F3", "#252526"), corner_radius=0)
        self.app = app
        self._events = (
            Events.PLUGIN_LOADED,
            Events.PLUGIN_UNLOADED,
            Events.PLUGIN_ENABLED,
            Events.PLUGIN_DISABLED,
            Events.PLUGIN_RELOADED,
            Events.PLUGINS_RELOADED,
        )
        for event in self._events:
            event_bus.subscribe(event, self._refresh_later)

        header = ctk.CTkFrame(self, height=35, fg_color=("#E8E8E8", "#2D2D2D"), corner_radius=0)
        header.pack(fill="x")
        header.pack_propagate(False)
        ctk.CTkLabel(
            header, text="EXTENSIONS", font=("Segoe UI", 11, "bold"),
            text_color=("#383838", "#CCCCCC"),
        ).pack(side="left", padx=10, pady=8)
        ctk.CTkButton(
            header, text="Importar snippets", width=120, height=24,
            command=self.import_snippets
        ).pack(side="right", padx=6, pady=5)
        ctk.CTkButton(
            header, text="Tema", width=55, height=24, command=self.import_theme
        ).pack(side="right", padx=6, pady=5)
        ctk.CTkButton(
            header, text="Recargar", width=70, height=24, command=self.reload_plugins
        ).pack(side="right", padx=6, pady=5)

        self.list_frame = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.list_frame.pack(fill="both", expand=True, padx=6, pady=6)
        self.refresh()

    @property
    def manager(self):
        return getattr(self.app, "plugin_manager", None) if self.app else None

    def _refresh_later(self, _payload=None):
        self.after(0, self.refresh)

    def reload_plugins(self):
        manager = self.manager
        if manager is not None:
            manager.poll()
        self.refresh()

    def refresh(self):
        for child in list(self.list_frame.winfo_children()):
            child.destroy()
        manager = self.manager
        plugins = manager.list_plugins() if manager is not None else []
        if not plugins:
            ctk.CTkLabel(
                self.list_frame,
                text="No hay plugins instalados.\nCopia un plugin en .nano/plugins/",
                text_color=("#666666", "#999999"),
                justify="left",
            ).pack(anchor="w", padx=8, pady=10)
            return
        for info in plugins:
            self._add_row(info)

    def _add_row(self, info):
        row = ctk.CTkFrame(self.list_frame, fg_color=("#EBEBEB", "#2D2D2D"))
        row.pack(fill="x", pady=3)
        name = info.get("name", "?")
        version = info.get("version", "")
        ctk.CTkLabel(
            row, text=f"{name}  v{version}", font=("Segoe UI", 11, "bold")
        ).pack(anchor="w", padx=8, pady=(6, 0))
        ctk.CTkLabel(
            row, text=info.get("description", ""), font=("Segoe UI", 10),
            text_color=("#666666", "#AAAAAA"), justify="left",
        ).pack(anchor="w", padx=8)
        actions = ctk.CTkFrame(row, fg_color="transparent")
        actions.pack(fill="x", padx=4, pady=(0, 6))
        label = "Desactivar" if info.get("enabled") else "Activar"
        ctk.CTkButton(
            actions, text=label, width=90, height=24,
            command=lambda n=name: self._toggle(n),
        ).pack(side="left", padx=4)
        ctk.CTkButton(
            actions, text="Detalles", width=70, height=24,
            command=lambda i=info: self._details(i),
        ).pack(side="left", padx=4)

    def _toggle(self, name):
        manager = self.manager
        if manager is None:
            return
        if manager.is_enabled(name):
            manager.disable(name)
        else:
            manager.enable(name)
        self.refresh()

    def import_snippets(self):
        """Delegar la importación al método de la app."""
        if self.app is not None:
            self.app.import_vscode_snippets()

    def import_theme(self):
        path = filedialog.askopenfilename(
            title="Importar tema de VSCode", filetypes=[("JSON", "*.json")]
        )
        if not path:
            return
        try:
            theme = parse_vscode_theme(path)
            applied = apply_theme(self.app, theme)
        except (OSError, ValueError) as exc:
            messagebox.showerror("Tema", f"No se pudo importar el tema: {exc}")
            return
        messagebox.showinfo(
            "Tema",
            f"Tema '{theme.name}' importado"
            + ("" if applied else " (sin widgets compatibles)"),
        )

    @staticmethod
    def _details(info):
        text = (
            f"{info.get('name')} v{info.get('version')}\n\n"
            f"{info.get('description', '')}\n\n"
            f"Estado: {'activo' if info.get('enabled') else 'inactivo'}"
        )
        messagebox.showinfo("Extensión", text)

    def destroy(self):
        for event in self._events:
            event_bus.unsubscribe(event, self._refresh_later)
        super().destroy()
