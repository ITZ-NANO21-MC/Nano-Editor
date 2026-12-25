"""VS Code style file explorer."""
import ast
import os
import re
import subprocess
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

import customtkinter as ctk

from core.icon_utils import render_ctk_icon, render_icon, render_tk_icon
from event_bus import Events, event_bus


def _tree_icon(name, color, size):
    """Icono del árbol como `PhotoImage` compatible con `ttk.Treeview`."""
    image = render_tk_icon(name, fill=color, size=size)
    if image is None:
        image = render_icon(name, fill=color, width=size)
    return image


class VSCodeFileTree(ctk.CTkFrame):
    WATCH_INTERVAL_MS = 2000

    def __init__(self, master, app=None):
        super().__init__(master, fg_color=("#F3F3F3", "#252526"), corner_radius=0)
        self.app = app
        self._watch_after_id = None
        self._destroyed = False
        self._workspace_snapshot = None
        
        # Header
        header = ctk.CTkFrame(self, height=35, fg_color=("#E8E8E8", "#2D2D2D"), corner_radius=0)
        header.pack(fill="x", side="top")
        header.pack_propagate(False)
        
        title = ctk.CTkLabel(
            header, text="EXPLORER", 
            font=("Segoe UI", 11, "bold"),
            text_color=("#383838", "#CCCCCC")
        )
        title.pack(side="left", padx=10, pady=8)
        
        # Icon cache
        self.tree_icons = {}
        self._create_tree_icons()
        
        # Buttons
        btn_frame = ctk.CTkFrame(header, fg_color="transparent")
        btn_frame.pack(side="right", padx=5)
        self.new_file_btn = self._make_header_button(
            btn_frame, "file-medical", "+", self.create_new_file
        )
        self.new_folder_btn = self._make_header_button(
            btn_frame, "folder-plus", "D", self.create_new_folder
        )
        self.refresh_btn = self._make_header_button(
            btn_frame, "sync-alt", "R", self.refresh
        )
        
        # Tree container
        tree_container = ctk.CTkFrame(self, fg_color="transparent")
        tree_container.pack(fill="both", expand=True, padx=0, pady=0)
        
        # Scrollbar
        scrollbar = ctk.CTkScrollbar(tree_container)
        scrollbar.pack(side="right", fill="y")
        
        # Treeview style
        self.style = ttk.Style()
        self.style.theme_use("default")
        self.update_tree_theme()
        
        self.tree = ttk.Treeview(
            tree_container,
            style="VSCode.Treeview",
            show="tree",
            selectmode="browse",
            yscrollcommand=scrollbar.set
        )
        self.tree.pack(fill="both", expand=True, side="left")
        scrollbar.configure(command=self.tree.yview)
        
        self.expanded = True
        self.current_path = None
        
        # Project Button
        self.project_btn = ctk.CTkButton(
            self, text="", anchor="w",
            fg_color="transparent", hover=False,
            font=("Segoe UI", 11, "bold"),
            command=self.toggle_project,
            height=25,
            corner_radius=0
        )
        self.project_btn.pack(fill="x", before=tree_container)
        
        # Bindings
        self.tree.bind("<<TreeviewOpen>>", self.on_open)
        self.tree.bind("<Double-1>", self.on_double_click)
        self.tree.bind("<Button-1>", self.on_click)
        self.bind("<Destroy>", self._on_destroy)

        # Subscribe to workspace/file changes (guardar referencias para desuscribir)
        self._bus_handlers = (
            (Events.WORKSPACE_CHANGED, self.on_workspace_changed),
            (Events.TAB_CHANGED, self._on_tab_changed),
            (Events.FILE_OPENED, self._on_file_opened),
        )
        for event, handler in self._bus_handlers:
            event_bus.subscribe(event, handler)
        
        # Load initial workspace
        if hasattr(self.app, 'workspace_manager') and self.app.workspace_manager.folders:
            self.on_workspace_changed(self.app.workspace_manager.folders)
        else:
            # Sin workspace: árbol vacío e invitación a abrir carpeta, sin
            # mostrar el directorio desde el que se lanzó el editor.
            self.on_workspace_changed([])

        self._schedule_watch()

    def _make_header_button(self, parent, icon_name: str, fallback_text: str, command):
        """Create a compact icon button for the explorer header."""
        icon_color = "#383838" if ctk.get_appearance_mode() == "Light" else "#CCCCCC"
        icon_img = render_ctk_icon(icon_name, fill=icon_color, size=14)
        btn = ctk.CTkButton(
            parent,
            text="" if icon_img is not None else fallback_text,
            image=icon_img,
            width=24,
            height=24,
            fg_color="transparent",
            hover_color=("#D8D8D8", "#3C3C3C"),
            text_color=("#383838", "#CCCCCC"),
            corner_radius=4,
            command=command,
        )
        btn.pack(side="left", padx=1)
        return btn

    def _get_target_directory(self) -> str | None:
        """Return the selected folder, parent of selected file, or workspace root."""
        try:
            selection = self.tree.selection()
            if selection:
                values = self.tree.item(selection[0], "values")
                if values:
                    path, kind = values[0], values[1]
                    if kind == "folder" and os.path.isdir(path):
                        return path
                    parent_dir = os.path.dirname(path)
                    if os.path.isdir(parent_dir):
                        return parent_dir
        except (tk.TclError, IndexError, KeyError):
            pass

        if self.current_path and os.path.isdir(self.current_path):
            return self.current_path

        wm = getattr(self.app, "workspace_manager", None)
        if wm and hasattr(wm, "get_folders"):
            for folder in wm.get_folders():
                if os.path.isdir(folder):
                    return folder
        return None

    def _resolve_new_entry_path(self, base_dir: str, name: str | None) -> str | None:
        """Validate and resolve a new file/folder name inside base_dir (no symlink escape)."""
        if not name:
            return None
        cleaned = name.strip()
        if not cleaned or "\0" in cleaned or cleaned in (".", "..") or os.path.isabs(cleaned):
            return None
        base_abs = os.path.abspath(base_dir)
        target = os.path.normpath(os.path.join(base_abs, cleaned))
        try:
            base_real = os.path.realpath(base_abs)
            target_real = os.path.realpath(target)
            if os.path.commonpath([base_real, target_real]) != base_real:
                return None
            wm = getattr(self.app, "workspace_manager", None)
            if wm and hasattr(wm, "get_folders"):
                roots = [os.path.realpath(f) for f in wm.get_folders()]
                if roots and not any(
                    os.path.commonpath([root, target_real]) == root for root in roots
                ):
                    return None
        except (OSError, ValueError):
            return None
        if target == base_abs:
            return None
        return target

    def create_new_file(self, name: str | None = None) -> str | None:
        """Create a new file in the active directory, refresh, and open it."""
        base_dir = self._get_target_directory()
        if not base_dir:
            return None
        if name is None:
            name = simpledialog.askstring("Nuevo archivo", "Nombre del archivo:", parent=self)
        target = self._resolve_new_entry_path(base_dir, name)
        if not target:
            return None
        if os.path.exists(target):
            messagebox.showwarning("Nuevo archivo", f"Ya existe: {os.path.basename(target)}")
            return None
        try:
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with open(target, "w", encoding="utf-8"):
                pass
        except (OSError, ValueError) as e:
            messagebox.showerror("Error", f"No se pudo crear el archivo: {e}")
            return None
        self.refresh()
        self.reveal_file(target)
        event_bus.emit(Events.FILE_OPEN_REQUEST, target)
        return target

    def create_new_folder(self, name: str | None = None) -> str | None:
        """Create a new folder in the active directory and reveal it."""
        base_dir = self._get_target_directory()
        if not base_dir:
            return None
        if name is None:
            name = simpledialog.askstring("Nueva carpeta", "Nombre de la carpeta:", parent=self)
        target = self._resolve_new_entry_path(base_dir, name)
        if not target:
            return None
        if os.path.exists(target):
            messagebox.showwarning("Nueva carpeta", f"Ya existe: {os.path.basename(target)}")
            return None
        try:
            os.makedirs(target, exist_ok=False)
        except (OSError, ValueError) as e:
            messagebox.showerror("Error", f"No se pudo crear la carpeta: {e}")
            return None
        self.refresh()
        self.reveal_file(target)
        return target

    def _create_tree_icons(self):
        """Creates PhotoImages for the treeview."""
        mode = ctk.get_appearance_mode()
        folder_color = "#D4A017" # Golden for folders
        file_color = "#333333" if mode == "Light" else "#CCCCCC"
        python_color = "#3776AB"
        js_color = "#F7DF1E"
        
        self.tree_icons = {
            "folder": _tree_icon("folder", folder_color, 16),
            "folder_open": _tree_icon("folder-open", folder_color, 16),
            "file": _tree_icon("file", file_color, 16),
            ".py": _tree_icon("python", python_color, 16),
            ".js": _tree_icon("js", js_color, 16),
            ".html": _tree_icon("html5", "#E34F26", 16),
            ".css": _tree_icon("css3-alt", "#1572B6", 16),
        }

    def _populate_tree(self, parent: str, path: str) -> None:
        """Populate tree with files and folders."""
        try:
            items = sorted(os.listdir(path))
            
            # Separate folders and files
            folders = [i for i in items if os.path.isdir(os.path.join(path, i)) and not i.startswith(".")]
            files = [i for i in items if os.path.isfile(os.path.join(path, i)) and not i.startswith(".")]
            
            # Add folders first
            for item in folders:
                item_path = os.path.join(path, item)
                node = self.tree.insert(
                    parent, "end",
                    text=f" {item}",
                    image=self.tree_icons.get("folder",""),
                    values=[item_path, "folder"],
                    open=False
                )
                # Add dummy child for lazy loading
                self.tree.insert(node, "end", text="")
            
            # Add files
            for item in files:
                item_path = os.path.join(path, item)
                ext = os.path.splitext(item)[1].lower()
                icon = self.tree_icons.get(ext, self.tree_icons["file"])
                self.tree.insert(
                    parent, "end",
                    text=f" {item}",
                    image=icon,
                    values=[item_path, "file"]
                )
        except (PermissionError, OSError):
            pass
    
    def update_tree_theme(self) -> None:
        """Update tree colors based on theme."""
        mode = ctk.get_appearance_mode()
        
        if mode == "Light":
            self.style.configure(
                "VSCode.Treeview",
                background="#FFFFFF",
                foreground="#333333",
                fieldbackground="#FFFFFF",
                borderwidth=0,
                font=("Segoe UI", 10),
                rowheight=22
            )
            self.style.configure(
                "VSCode.Treeview.Heading",
                background="#F3F3F3",
                foreground="#333333",
                borderwidth=0
            )
            self.style.map(
                "VSCode.Treeview",
                background=[("selected", "#CCE8FF")],
                foreground=[("selected", "#000000")]
            )
        else:
            self.style.configure(
                "VSCode.Treeview",
                background="#252526",
                foreground="#CCCCCC",
                fieldbackground="#252526",
                borderwidth=0,
                font=("Segoe UI", 10),
                rowheight=22
            )
            self.style.configure(
                "VSCode.Treeview.Heading",
                background="#2D2D2D",
                foreground="#CCCCCC",
                borderwidth=0
            )
            self.style.map(
                "VSCode.Treeview",
                background=[("selected", "#094771")],
                foreground=[("selected", "#FFFFFF")]
            )
    
    def toggle_project(self) -> None:
        """Toggle project tree visibility."""
        if self.expanded:
            for item in self.tree.get_children():
                self.tree.item(item, open=False)
                # Ensure the icon matches closed state
                values = self.tree.item(item, "values")
                if values and values[1] == "folder":
                    self.tree.item(item, image=self.tree_icons.get("folder",""))
            self.project_btn.configure(text="▶ WORKSPACE")
            self.expanded = False
        else:
            for item in self.tree.get_children():
                self.tree.item(item, open=True)
                # Ensure root folders keep open icon if they have children
                values = self.tree.item(item, "values")
                if values and values[1] == "folder":
                    self.tree.item(item, image=self.tree_icons.get("folder_open",""))
            self.project_btn.configure(text="▼ WORKSPACE")
            self.expanded = True
    
    def on_workspace_changed(self, folders: list) -> None:
        """Handle workspace changes."""
        self.tree.delete(*self.tree.get_children())
        self.project_btn.configure(text="▼ WORKSPACE")
        self.expanded = True
        
        if not folders:
            self.current_path = None
            self._workspace_snapshot = ()
            return
            
        self.current_path = folders[0] # Keep a primary path for fallbacks
        
        for folder in folders:
            project_name = os.path.basename(folder) or folder
            node = self.tree.insert(
                "", "end",
                text=f" {project_name}",
                image=self.tree_icons.get("folder_open",""),
                values=[folder, "folder"],
                open=True
            )
            self._populate_tree(node, folder)
            event_bus.emit(Events.FOLDER_OPENED, folder)
            
            # Sync Git repo path with primary workspace folder
            if folder == folders[0] and hasattr(self, 'app') and hasattr(self.app, 'source_panel'):
                self.app.source_panel.update_repo_path(folder)

        self._workspace_snapshot = self._snapshot_workspace()
        self._reveal_active_file()

    def _snapshot_workspace(self) -> tuple:
        """Capture directory entries for loaded folder nodes in the tree."""
        entries = []
        try:
            stack = list(self.tree.get_children(""))
            while stack:
                item = stack.pop(0)
                values = self.tree.item(item, "values")
                if not values or len(values) < 2 or values[1] != "folder":
                    continue
                folder_path = values[0]
                children = self.tree.get_children(item)
                # Only watch folders whose children have actually been loaded
                if len(children) == 1 and not self.tree.item(children[0], "text"):
                    continue
                try:
                    names = tuple(
                        sorted(n for n in os.listdir(folder_path) if not n.startswith("."))
                    )
                except OSError:
                    names = None
                entries.append((folder_path, names))
                stack.extend(children)
        except (tk.TclError, OSError):
            return ()
        return tuple(entries)

    def _find_folder_item_by_path(self, path: str):
        """Find a loaded folder node by its stored path."""
        target = os.path.normpath(os.path.abspath(path))
        stack = list(self.tree.get_children(""))
        while stack:
            item = stack.pop(0)
            values = self.tree.item(item, "values")
            if values and len(values) >= 2 and values[1] == "folder":
                if os.path.normpath(os.path.abspath(values[0])) == target:
                    return item
                stack.extend(self.tree.get_children(item))
        return None

    def _sync_workspace(self) -> None:
        """Differential sync: add/remove changed nodes without collapsing or re-emitting FOLDER_OPENED."""
        if self._destroyed:
            return
        try:
            snapshot = self._snapshot_workspace()
            if self._workspace_snapshot is not None and snapshot == self._workspace_snapshot:
                return
            for folder_path, names in snapshot:
                if names is None:
                    continue
                item = self._find_folder_item_by_path(folder_path)
                if item is None:
                    continue
                desired = {os.path.join(folder_path, name) for name in names}
                existing: dict[str, list[str]] = {}
                for child in self.tree.get_children(item):
                    values = self.tree.item(child, "values")
                    if values:
                        existing.setdefault(values[0], []).append(child)
                for child_path, nodes in existing.items():
                    if child_path not in desired:
                        self.tree.delete(*nodes)
                for child_path in sorted(desired - set(existing)):
                    name = os.path.basename(child_path)
                    if os.path.isdir(child_path) and not os.path.islink(child_path):
                        node = self.tree.insert(
                            item, "end", text=f" {name}",
                            image=self.tree_icons.get("folder", ""),
                            values=[child_path, "folder"], open=False,
                        )
                        self.tree.insert(node, "end", text="")
                    elif os.path.isfile(child_path):
                        ext = os.path.splitext(name)[1].lower()
                        self.tree.insert(
                            item, "end", text=f" {name}",
                            image=self.tree_icons.get(ext, self.tree_icons["file"]),
                            values=[child_path, "file"],
                        )
            self._workspace_snapshot = self._snapshot_workspace()
        except (tk.TclError, OSError):
            pass

    def _schedule_watch(self) -> None:
        """Schedule the next workspace polling tick."""
        if self._destroyed:
            return
        self._cancel_watch()
        self._watch_after_id = self.after(self.WATCH_INTERVAL_MS, self._poll_workspace_changes)

    def _cancel_watch(self) -> None:
        """Cancel any pending workspace polling callback."""
        if self._watch_after_id is not None:
            try:
                self.after_cancel(self._watch_after_id)
            except tk.TclError:
                pass
            self._watch_after_id = None

    def _poll_workspace_changes(self) -> None:
        """Check loaded workspace folders for disk changes with a differential sync."""
        self._watch_after_id = None
        if self._destroyed:
            return
        self._sync_workspace()
        self._schedule_watch()

    def _cleanup(self) -> None:
        """Cancel watcher timer and unsubscribe from the global event bus."""
        if self._destroyed:
            return
        self._destroyed = True
        self._cancel_watch()
        for event, handler in getattr(self, "_bus_handlers", ()):
            event_bus.unsubscribe(event, handler)

    def _on_destroy(self, _event=None) -> None:
        """Catch cascade destruction from Tk root without overriding widget teardown."""
        self._cleanup()

    def destroy(self):
        """Cancel watcher timer, unsubscribe from event bus, and destroy widget."""
        self._cleanup()
        super().destroy()

    def load_directory(self, path: str) -> None:
        """Load a directory only when it is not already inside an open workspace root."""
        target = os.path.normpath(os.path.abspath(path))
        if self._find_root_for_path(target) is not None:
            self.reveal_file(target)
            return
        if hasattr(self.app, 'workspace_manager'):
            self.app.workspace_manager.clear()
            self.app.workspace_manager.add_folder(path)
        else:
            self.on_workspace_changed([path])
    def on_open(self, event: tk.Event) -> None:
        """Handle folder expansion."""
        try:
            item = self.tree.focus()
            values = self.tree.item(item, "values")
            
            if not values or values[1] != "folder":
                return
            
            path = values[0]
            
            # Check if already loaded
            children = self.tree.get_children(item)
            if len(children) == 1 and not self.tree.item(children[0], "text"):
                # Remove dummy and load real content
                self.tree.delete(children[0])
                self._populate_tree(item, path)
                
                # Update icon
                self.tree.item(item, image=self.tree_icons.get("folder_open",""))
        except (tk.TclError, IndexError, KeyError):
            pass
    
    def on_click(self, event: tk.Event) -> None:
        """Handle folder collapse."""
        try:
            item = self.tree.identify("item", event.x, event.y)
            if item:
                values = self.tree.item(item, "values")
                if values and values[1] == "folder":
                    if self.tree.item(item, "open"):
                        # Update icon to closed
                        self.tree.item(item, image=self.tree_icons.get("folder",""))
        except (tk.TclError, IndexError, KeyError):
            pass
    
    def on_double_click(self, event: tk.Event) -> None:
        """Handle file double-click."""
        try:
            item = self.tree.focus()
            values = self.tree.item(item, "values")
            
            if not values:
                return
            
            path = values[0]
            file_type = values[1]
            
            if file_type == "file" and os.path.isfile(path):
                # Request file open via EventBus
                event_bus.emit(Events.FILE_OPEN_REQUEST, path)
        except (tk.TclError, IndexError, AttributeError, OSError) as e:
            from logger import logger
            logger.error(f"Error in on_double_click: {e}")
    
    def refresh(self) -> None:
        """Refresh current workspace directories."""
        if hasattr(self.app, 'workspace_manager'):
            folders = self.app.workspace_manager.get_folders()
            self.on_workspace_changed(folders)
        elif self.current_path:
            self.on_workspace_changed([self.current_path])

    def _on_tab_changed(self, tab) -> None:
        """Reveal active file when the user switches tabs."""
        path = getattr(tab, "file_path", None)
        if path:
            self.reveal_file(path)

    def _on_file_opened(self, payload) -> None:
        """Reveal file on open events (path or tab-like payload)."""
        path = payload if isinstance(payload, str) else getattr(payload, "file_path", None)
        if path:
            self.reveal_file(path)

    def _reveal_active_file(self) -> None:
        """Reveal the currently active editor file, if any."""
        try:
            tab_manager = getattr(self.app, "tab_manager", None)
            if not tab_manager or not hasattr(tab_manager, "get_current_tab"):
                return
            tab = tab_manager.get_current_tab()
            path = getattr(tab, "file_path", None) if tab else None
            if path:
                self.reveal_file(path)
        except Exception:
            pass

    def reveal_file(self, path: str) -> bool:
        """Expand and select the given file in the tree if it is inside the workspace."""
        try:
            target = os.path.normpath(os.path.abspath(path))
            root_item = self._find_root_for_path(target)
            if not root_item:
                return False

            root_path = os.path.normpath(self.tree.item(root_item, "values")[0])
            if target == root_path:
                self.tree.selection_set(root_item)
                self.tree.focus(root_item)
                self.tree.see(root_item)
                return True

            rel = os.path.relpath(target, root_path)
            if rel.startswith(".."):
                return False

            current_item = root_item
            current_path = root_path
            self._ensure_loaded(current_item, current_path)

            for part in rel.split(os.sep):
                if not part or part == ".":
                    continue
                current_path = os.path.join(current_path, part)
                next_item = self._find_child_by_path(current_item, current_path)
                if not next_item:
                    return False
                current_item = next_item
                values = self.tree.item(current_item, "values")
                if values and values[1] == "folder":
                    self._ensure_loaded(current_item, current_path)

            self.tree.selection_set(current_item)
            self.tree.focus(current_item)
            self.tree.see(current_item)
            return True
        except (tk.TclError, IndexError, KeyError, ValueError, OSError):
            return False

    def _find_root_for_path(self, target: str):
        """Find the workspace root tree item that contains target."""
        best_item = None
        best_len = -1
        for item in self.tree.get_children(""):
            values = self.tree.item(item, "values")
            if not values:
                continue
            root_path = os.path.normpath(os.path.abspath(values[0]))
            try:
                common = os.path.commonpath([root_path, target])
            except ValueError:
                continue
            if common == root_path and len(root_path) > best_len:
                best_item = item
                best_len = len(root_path)
        return best_item

    def _find_child_by_path(self, parent_item: str, target_path: str):
        """Find a direct child whose stored path matches target_path."""
        target = os.path.normpath(os.path.abspath(target_path))
        for child in self.tree.get_children(parent_item):
            values = self.tree.item(child, "values")
            if not values:
                continue
            child_path = os.path.normpath(os.path.abspath(values[0]))
            if child_path == target:
                return child
        return None

    def _ensure_loaded(self, item: str, path: str) -> None:
        """Ensure a folder node children are loaded and expanded."""
        values = self.tree.item(item, "values")
        if not values or values[1] != "folder":
            return
        children = self.tree.get_children(item)
        if len(children) == 1 and not self.tree.item(children[0], "text"):
            self.tree.delete(children[0])
            self._populate_tree(item, path)
        if not self.tree.item(item, "open"):
            self.tree.item(item, open=True)
            self.tree.item(item, image=self.tree_icons.get("folder_open", self.tree_icons.get("folder")))


# Sections at bottom
class VSCodeSections(ctk.CTkFrame):
    """Bottom sections for Explorer (Outline, Timeline)."""
    def __init__(self, master, app):
        super().__init__(master, fg_color=("#F3F3F3", "#252526"), corner_radius=0)
        self.app = app
        
        # Icon cache for symbols
        self.symbol_icons = {}
        self._create_symbol_icons()
        
        # Outline Section
        self.outline_btn = ctk.CTkButton(
            self, text="▼ OUTLINE", anchor="w",
            fg_color="transparent", hover_color=("#E0E0E0", "#2A2D2E"),
            font=("Segoe UI", 10, "bold"), corner_radius=0, height=25,
            text_color=("#333333", "#CCCCCC"),
            command=self.toggle_outline
        )
        self.outline_btn.pack(fill="x", padx=0, pady=0)
        
        self.outline_container = ctk.CTkFrame(self, fg_color="transparent")
        self.outline_container.pack(fill="both", expand=True)
        
        self.outline_tree = ttk.Treeview(
            self.outline_container,
            show="tree",
            selectmode="browse",
            style="VSCode.Treeview"
        )
        self.outline_tree.pack(fill="both", expand=True, padx=5, pady=2)
        
        # Timeline Section
        self.timeline_btn = ctk.CTkButton(
            self, text="▼ TIMELINE", anchor="w",
            fg_color="transparent", hover_color=("#E0E0E0", "#2A2D2E"),
            font=("Segoe UI", 10, "bold"), corner_radius=0, height=25,
            text_color=("#333333", "#CCCCCC"),
            command=self.toggle_timeline
        )
        self.timeline_btn.pack(fill="x", padx=0, pady=0)
        
        self.timeline_container = ctk.CTkFrame(self, fg_color="transparent")
        self.timeline_container.pack(fill="both", expand=True)
        
        self.timeline_list = tk.Listbox(
            self.timeline_container,
            bg=("#FFFFFF" if ctk.get_appearance_mode() == "Light" else "#252526"),
            fg=("#333333" if ctk.get_appearance_mode() == "Light" else "#CCCCCC"),
            font=("Segoe UI", 9),
            borderwidth=0,
            highlightthickness=0,
            selectbackground=("#CCE8FF" if ctk.get_appearance_mode() == "Light" else "#094771"),
            selectforeground=("#000000" if ctk.get_appearance_mode() == "Light" else "#FFFFFF")
        )
        self.timeline_list.pack(fill="both", expand=True, padx=10, pady=5)
        
        self.outline_expanded = True
        self.timeline_expanded = True
        
        # Bindings
        self.outline_tree.bind("<Double-1>", self.on_outline_click)
        
        # Subscribe to tab changes
        event_bus.subscribe(Events.TAB_CHANGED, self.on_tab_changed)

    def _create_symbol_icons(self):
        """Creates PhotoImages for code symbols."""
        self.symbol_icons = {
            "class": _tree_icon("cube", "#B180D7", 14),
            "function": _tree_icon("terminal", "#4A9EFF", 14),
            "method": _tree_icon("bolt", "#4A9EFF", 14),
            "variable": _tree_icon("info-circle", "#4FC1FF", 14),
            "macro": _tree_icon("hashtag", "#CCCCCC", 14),
            "namespace": _tree_icon("archive", "#D4A017", 14)
        }
        
    def toggle_outline(self):
        """Toggle outline section visibility."""
        if self.outline_expanded:
            self.outline_btn.configure(text="▶ OUTLINE")
            self.outline_container.pack_forget()
        else:
            self.outline_btn.configure(text="▼ OUTLINE")
            self.outline_container.pack(fill="both", expand=True)
        self.outline_expanded = not self.outline_expanded

    def toggle_timeline(self):
        """Toggle timeline section visibility."""
        if self.timeline_expanded:
            self.timeline_btn.configure(text="▶ TIMELINE")
            self.timeline_container.pack_forget()
        else:
            self.timeline_btn.configure(text="▼ TIMELINE")
            self.timeline_container.pack(fill="both", expand=True)
        self.timeline_expanded = not self.timeline_expanded

    def on_tab_changed(self, tab):
        """Handle tab change by updating both Outline and Timeline."""
        self.update_outline(tab)
        self.update_timeline(tab)

    def update_outline(self, tab):
        """
        Analiza el contenido del archivo según su extensión para generar el esquema.
        Soporta Python (AST), JavaScript, HTML y CSS (Regex).
        """
        self.outline_tree.delete(*self.outline_tree.get_children())
        
        if not tab or not tab.file_path:
            return

        content = self.app.tab_manager.text_area.get("1.0", "end-1c")
        ext = os.path.splitext(tab.file_path)[1].lower()
        
        if ext == ".py":
            self._parse_python(content)
        elif ext in [".js", ".ts"]:
            self._parse_javascript(content)
        elif ext in [".html", ".htm"]:
            self._parse_html(content)
        elif ext == ".css":
            self._parse_css(content)
        elif ext in [".c", ".cpp", ".cc", ".h", ".hpp"]:
            self._parse_cpp(content)

    def _parse_python(self, content):
        """Usa AST para un análisis preciso de Python."""
        try:
            tree = ast.parse(content)
            for node in ast.iter_child_nodes(tree):
                if isinstance(node, ast.ClassDef):
                    class_id = self.outline_tree.insert(
                        "", "end", text=f" {node.name}", 
                        image=self.symbol_icons["class"],
                        values=[node.lineno], open=True
                    )
                    for subnode in node.body:
                        if isinstance(subnode, ast.FunctionDef):
                            self.outline_tree.insert(
                                class_id, "end", text=f" {subnode.name}", 
                                image=self.symbol_icons["method"],
                                values=[subnode.lineno]
                            )
                elif isinstance(node, ast.FunctionDef):
                    self.outline_tree.insert(
                        "", "end", text=f" {node.name}", 
                        image=self.symbol_icons["function"],
                        values=[node.lineno]
                    )
        except SyntaxError: pass

    def _parse_javascript(self, content):
        """Usa Regex para encontrar clases y funciones en JS."""
        patterns = [
            (r'class\s+([a-zA-Z0-9_$]+)', self.symbol_icons["class"]),
            (r'function\s+([a-zA-Z0-9_$]+)', self.symbol_icons["function"]),
            (r'(?:const|let|var)\s+([a-zA-Z0-9_$]+)\s*=\s*\(.*?\)\s*=>', self.symbol_icons["method"])
        ]
        self._apply_regex_outline(content, patterns)

    def _parse_html(self, content):
        """Usa Regex para encontrar IDs y etiquetas importantes en HTML."""
        lines = content.split('\n')
        for i, line in enumerate(lines, 1):
            # Elementos con ID
            match_id = re.search(r'<([a-zA-Z0-9]+)\s+[^>]*id=["\']([^"\']+)["\']', line)
            if match_id:
                self.outline_tree.insert(
                    "", "end", text=f" #{match_id.group(2)}", 
                    image=self.symbol_icons["variable"], values=[i]
                )
            # Encabezados
            match_h = re.search(r'<(h[1-6])(?:\s+[^>]*)?>(.*?)</h[1-6]>', line)
            if match_h:
                self.outline_tree.insert(
                    "", "end", text=f" {match_h.group(2)[:20]}", 
                    image=self.symbol_icons["macro"], values=[i]
                )

    def _parse_css(self, content):
        """Usa Regex para encontrar selectores en CSS."""
        pattern = r'([.#a-zA-Z][^{]*)\s*\{'
        lines = content.split('\n')
        for i, line in enumerate(lines, 1):
            match = re.search(pattern, line)
            if match:
                selector = match.group(1).strip()
                if selector and not selector.startswith("@"):
                    self.outline_tree.insert(
                        "", "end", text=f" {selector[:25]}", 
                        image=self.symbol_icons["variable"], values=[i]
                    )

    def _parse_cpp(self, content):
        """Usa Regex para encontrar símbolos en C/C++."""
        patterns = [
            (r'(?:class|struct)\s+([a-zA-Z0-9_$]+)\s*(?::\s*[^{]*)?\{', self.symbol_icons["class"]),
            (r'namespace\s+([a-zA-Z0-9_$]+)\s*\{', self.symbol_icons["namespace"]),
            (r'^\s*#\s*define\s+([a-zA-Z0-9_$]+)', self.symbol_icons["macro"]),
            (r'(?:[\w:]+\s+)+([\w:]+)\s*\([^)]*\)\s*(?:const)?\s*\{', self.symbol_icons["method"])
        ]
        self._apply_regex_outline(content, patterns)

    def _apply_regex_outline(self, content, patterns):
        """Aplica patrones regex línea por línea para generar el esquema."""
        lines = content.split('\n')
        for i, line in enumerate(lines, 1):
            for pattern, icon_img in patterns:
                match = re.search(pattern, line)
                if match:
                    self.outline_tree.insert(
                        "", "end", text=f" {match.group(1)}", 
                        image=icon_img, values=[i]
                    )

    def on_outline_click(self, event):
        """Handles double-click on outline items to navigate to the code line."""
        item = self.outline_tree.focus()
        if item:
            values = self.outline_tree.item(item, "values")
            if values:
                line_num = int(values[0])
                self.app.open_file_at_line(self.app.tab_manager.get_current_tab().file_path, line_num)

    def update_timeline(self, tab):
        """
        Updates the timeline list with git history for the current file.
        """
        self.timeline_list.delete(0, tk.END)
        
        if not tab or not tab.file_path:
            self.timeline_list.insert(tk.END, " No file selected")
            return
            
        file_path = tab.file_path
        if not os.path.exists(file_path):
            self.timeline_list.insert(tk.END, " File not saved")
            return

        try:
            dir_path = os.path.dirname(file_path)
            # Format: hash - relative_date : subject
            log_format = "%h - %ar : %s"
            cmd = ["git", "-C", dir_path, "log", "-n", "20", f"--pretty=format:{log_format}", "--", file_path]
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode == 0 and result.stdout:
                lines = result.stdout.split('\n')
                for line in lines:
                    self.timeline_list.insert(tk.END, f" {line}")
            else:
                self.timeline_list.insert(tk.END, " No history found")
        except Exception:
            self.timeline_list.insert(tk.END, " History unavailable")
