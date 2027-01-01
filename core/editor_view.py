"""NanoEditor v3.0 - Modern, clean and lightweight GUI."""
import customtkinter as ctk
import tkinter as tk
from tkinter import filedialog, messagebox
from core.tab_manager import (
    TabManager,
    scan_tabs_for_external_changes,
    signature_from_stat,
)
from core.snippets import SnippetManager
from ui.file_tree import VSCodeFileTree, VSCodeSections
from ui.sidebar import VSCodeSidebar, SearchPanel, SettingsPanel
from ui.extensions_panel import ExtensionsPanel
from ui.test_explorer import TestExplorer
from ui.git_panel import GitPanel
from ui.ai_panel import AIAssistantPanel
from ui.ai_session_panel import AISessionPanel
from ui.gemini_client import GeminiClient
from terminal.panel import TerminalPanel
from ui.agent_panel import AgentPanel
from ui.debug_panel import DebugPanel
from core.debugger.execution_controller import ExecutionController
from ui.status_bar import StatusBar
from core.find_replace import FindReplaceWindow
from ai.assistant import AIAssistant
from ai.client import AIClient
from ai.completion import completion_engine
from ai.snippet_import import install_vscode_snippets_from_file
from ui.shortcuts_window import ShortcutsWindow
from ui.about_window import AboutWindow
from ui.references_window import ReferencesWindow
from ai.file_operations import AIFileOperations
from navigation.project_context import ProjectContext
from navigation.project_search import ProjectSearchWindow
from navigation.goto_definition import GotoDefinition, setup_goto_definition_bindings
from ui.rename_dialog import RenameDialog
from core.refactoring.extractor import Extractor
from core.refactoring.mover import Mover
from core.workspace.workspace_manager import WorkspaceManager
from core.tasks.task_runner import TaskRunner
from core.session_manager import SessionManager
from core.testing import CoverageReader, TestRunner
from core.testing.coverage_highlighter import apply_coverage, clear_coverage
from plugins.plugin_manager import PluginManager
from ai.handler import AIHandler
from core.file_handler import FileHandler
from ui.menu_bar import ModernMenuBar
import os
import queue
import shlex
import shutil
import threading
from typing import Optional
from logger import logger
from event_bus import Events, event_bus
from ui.visual_feedback import VisualFeedback


class App(ctk.CTk, AIHandler, FileHandler):
    _EDITOR_ROW_WEIGHT = 70
    _TERMINAL_ROW_WEIGHT = 15
    _GEMINI_ROW_WEIGHT = 15
    _SIDEBAR_MINSIZE = 48
    _PANEL_CONTAINER_MINSIZE = 250

    def __init__(self):
        super().__init__()
        
        logger.info("Starting NanoEditor v3.0")
        self.title("NanoEditor v3.0")
        self.geometry("1400x900")
        self.current_file = None
        self.file_tree_visible = True
        self.feedback = None
        
        # 1. Setup Main Layout
        main, content = self._setup_ui()

        # 2. Workspace y sesión ANTES de los paneles: ningún componente debe
        #    usar os.getcwd() como fallback (apuntaría al repo de NanoEditor).
        self._init_workspace_early()

        # 3. Initialize Panels & UI Components
        self._init_panels(content, main)
        self._init_components()
        self._init_bindings()

        # 4. Restaurar pestañas/cursor del último proyecto
        self.after(500, self._restore_session)  # Delay to let UI render
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _init_workspace_early(self) -> None:
        """Crear workspace/sesión y restaurar el proyecto antes de los paneles."""
        self.workspace_manager = WorkspaceManager()
        self.session_manager = SessionManager(self)
        self.session_manager.restore_workspace()

    def _workspace_root_or_neutral(self) -> str:
        """Raíz del proyecto normalizada (o directorio neutro si no hay una)."""
        return str(self.session_manager.project_root())

    def _setup_ui(self):
        """Setup main window layout and containers."""
        ctk.set_appearance_mode("dark")
        
        # Main container
        main = ctk.CTkFrame(self, fg_color="transparent")
        main.pack(fill="both", expand=True)
        
        # Menu bar
        self.menu_bar = ModernMenuBar(main, self)
        self.menu_bar.pack(fill="x", side="top")
        
        # Content area
        content = ctk.CTkFrame(main, fg_color="transparent")
        content.pack(fill="both", expand=True)
        self.content = content
        
        # Grid configuration
        content.grid_rowconfigure(0, weight=self._EDITOR_ROW_WEIGHT)    # Editor: 70%
        content.grid_rowconfigure(1, weight=self._TERMINAL_ROW_WEIGHT)  # Terminal: 15%
        content.grid_rowconfigure(2, weight=self._GEMINI_ROW_WEIGHT)    # Panel IA Chat: 15%
        
        content.grid_columnconfigure(0, weight=0, minsize=self._SIDEBAR_MINSIZE)          # Sidebar
        content.grid_columnconfigure(1, weight=0, minsize=self._PANEL_CONTAINER_MINSIZE)  # Panel
        content.grid_columnconfigure(2, weight=1)                                         # Editor
        
        return main, content

    def _init_panels(self, content, main):
        """Initialize all UI panels."""
        # Activity bar (sidebar)
        self.sidebar = VSCodeSidebar(content, self)
        self.sidebar.grid(row=0, column=0, rowspan=3, sticky="ns")
        
        # Panel container (for explorer, search, etc.)
        self.panel_container = ctk.CTkFrame(content, fg_color="transparent")
        self.panel_container.grid(row=0, column=1, rowspan=3, sticky="nsew")
        self.panel_container.grid_rowconfigure(0, weight=1)
        self.panel_container.grid_rowconfigure(1, weight=0)
        
        # Create all panels
        self.explorer_panel = ctk.CTkFrame(self.panel_container, fg_color="transparent")
        self.explorer_panel.grid_rowconfigure(0, weight=1)
        self.explorer_panel.grid_rowconfigure(1, weight=0)
        
        self.file_tree = VSCodeFileTree(self.explorer_panel, self)
        self.file_tree.grid(row=0, column=0, sticky="nsew")
        
        self.sections = VSCodeSections(self.explorer_panel, self)
        self.sections.grid(row=1, column=0, sticky="ew")
        
        self.search_panel = SearchPanel(self.panel_container, self)
        self.source_panel = GitPanel(self.panel_container, self)
        self.debug_panel_view = DebugPanel(self.panel_container, self)
        self.run_panel = self.debug_panel_view  # Alias for backward compatibility
        self.ai_panel = AIAssistantPanel(self.panel_container, self)
        self.extensions_panel = ExtensionsPanel(self.panel_container, app=self)
        self.settings_panel = SettingsPanel(self.panel_container, self)
        neutral_root = self._workspace_root_or_neutral()
        self.test_runner = TestRunner(
            root_dir=neutral_root,
            history_dir=os.path.join(neutral_root, ".nano", "testing"),
        )
        self.test_explorer = TestExplorer(self.panel_container, app=self, runner=self.test_runner)
        
        # Show explorer by default
        self.current_panel = self.explorer_panel
        self.explorer_panel.grid(row=0, column=0, rowspan=3, sticky="nsew")
        
        # Tab manager
        self.tab_manager = TabManager(content)
        self.tab_manager.grid(row=0, column=2, sticky="nsew", padx=5, pady=5)
        
        # Terminal
        self.terminal_panel = TerminalPanel(content)
        self.terminal_panel.grid(row=1, column=2, sticky="nsew", padx=5, pady=5)
        self.terminal = self.terminal_panel # Alias
        
        # Panel IA Chat
        self.gemini_client = GeminiClient()
        self.gemini_panel = AISessionPanel(
            content,
            self.gemini_client,
            context_provider=self._get_project_context,
            app=self
        )
        self.gemini_panel.grid(row=2, column=2, sticky="nsew", padx=5, pady=5)

        # Agent panel (Sidebar)
        self.agent_panel = AgentPanel(self.panel_container, app=self)
        
        # Status bar
        self.status_bar = StatusBar(main)
        self.status_bar.pack(fill="x", side="bottom")
        
        # Wire breakpoint manager to line numbers
        if hasattr(self.tab_manager, 'line_numbers') and self.tab_manager.line_numbers:
            self.debug_panel_view.connect_line_numbers(self.tab_manager.line_numbers)
        
        # Setup execution controller
        self._exec_controller = ExecutionController(
            on_output=self._on_debug_output,
            on_finished=self._on_debug_finished,
            on_line_change=self._on_debug_line_change,
            on_capture=self._on_debug_capture
        )
        self.debug_panel_view.exec_controller = self._exec_controller
        self._refresh_layout_weights()

    def _init_components(self):
        """Initialize logic components."""
        # Visual feedback
        self.feedback = VisualFeedback(self)
        
        # Workspace: ya fue restaurado en __init__, no se añade cwd aquí.
        self.task_runner = TaskRunner(self)
        event_bus.subscribe(Events.WORKSPACE_CHANGED, self._on_workspace_snippets_changed)
        self._reload_snippet_libraries()

        root = self._workspace_root_or_neutral()
        self.plugin_manager = PluginManager(
            os.path.join(root, ".nano", "plugins"),
            event_bus=event_bus,
            app=self,
            workspace_root=root,
        )
        self.plugin_manager.load_all()
        self.extensions_panel.refresh()
        self.after(2000, self._poll_plugins)
        
        # AI components
        self.assistance_client = AIClient().backend_for("assistant")
        self.ai_assistant = AIAssistant(client=self.assistance_client)
        completion_engine.ai = AIAssistant(
            client=AIClient().backend_for("autocomplete")
        )
        self.ai_file_ops = AIFileOperations(self._workspace_root_or_neutral())
        
        # Goto definition
        self.goto_def = GotoDefinition(
            self.tab_manager.text_area,
            self.open_file_at_line
        )
        setup_goto_definition_bindings(
            self.tab_manager.text_area,
            self.handle_goto_definition
        )
        
        # Subscribe to events
        event_bus.subscribe(Events.FILE_OPEN_REQUEST, self.open_file)
        event_bus.subscribe(Events.USER_NOTIFICATION, self._on_user_notification)

        # T-093: monitor de cambios externos en disco sin bloquear el hilo de Tk
        self._closing = False
        self._external_check_inflight = False
        self._external_results: queue.Queue = queue.Queue()
        self._external_drain_after = None
        self._external_poll_after = self.after(2000, self._poll_external_changes)

        self.update_status_bar()

    def _on_user_notification(self, payload):
        """Programar una notificación de la IA en el hilo de la UI."""
        if not isinstance(payload, dict):
            payload = {"message": str(payload), "type": "info"}
        message = str(payload.get("message", ""))
        kind = str(payload.get("type", "info"))
        self.after(0, lambda: self._show_user_notification(message, kind))

    def _show_user_notification(self, message: str, kind: str) -> None:
        handler = getattr(self.feedback, f"show_{kind}", None)
        if not callable(handler):
            handler = self.feedback.show_info
        handler(message)

    def _init_bindings(self):
        """Setup event bindings."""
        # Bindings
        self.tab_manager.text_area.bind("<KeyRelease>", self.update_status_bar)
        self.tab_manager.text_area.bind("<Button-1>", self.update_status_bar)
        self.bind("<FocusIn>", self._on_window_focus_in)
        
        # Shortcuts
        self.bind("<Control-o>", lambda e: self.open_file())
        self.bind("<Control-s>", lambda e: self.save_file())
        self.bind("<Control-n>", lambda e: self.tab_manager.new_tab())
        self.bind("<Control-w>", lambda e: self.tab_manager.close_tab(self.tab_manager.current_tab_index))
        self.bind("<Control-f>", lambda e: self.open_find_replace_window())
        self.bind("<Control-Shift-F>", lambda e: self.show_search())
        self.bind("<Control-Shift-E>", lambda e: self.show_explorer())
        self.bind("<Control-Shift-G>", lambda e: self.show_source_control())
        self.bind("<Control-Shift-D>", lambda e: self.show_run_debug())
        self.bind("<Control-Shift-A>", lambda e: self.show_ai_assistant())
        self.bind("<Control-Shift-X>", lambda e: self.show_extensions())
        self.bind("<Control-comma>", lambda e: self.show_settings())
        self.bind("<Control-Shift-Z>", lambda e: self.show_agent()) # New shortcut for Agent
        
        # Refactoring bindings
        self.tab_manager.text_area.bind("<F2>", lambda e: self.show_rename_dialog())
        self.tab_manager.text_area.bind("<Control-e>", lambda e: self.extract_method())
        self.tab_manager.text_area.bind("<Control-l>", lambda e: self.extract_variable())
        self.tab_manager.text_area.bind("<Control-m>", lambda e: self.move_to_file())

        # Bind editing shortcuts directly to text_area to prevent bubbling
        self.tab_manager.text_area.bind("<Control-a>", lambda e: self.select_all())
        self.tab_manager.text_area.bind("<Control-c>", self.copy_text)
        self.tab_manager.text_area.bind("<Control-x>", self.cut_text)
        self.tab_manager.text_area.bind("<Control-v>", self.paste_text)

    @staticmethod
    def _is_grid_managed(widget) -> bool:
        """Return True when a widget is currently placed in the grid."""
        try:
            return bool(widget.grid_info())
        except (tk.TclError, AttributeError, RuntimeError):
            return False

    def _refresh_layout_weights(self) -> None:
        """Reconfigura pesos y minsize del grid principal según los paneles visibles."""
        content = getattr(self, "content", None)
        if content is None:
            return

        panel_container = getattr(self, "panel_container", None)
        terminal = getattr(self, "terminal", None) or getattr(self, "terminal_panel", None)
        gemini = getattr(self, "gemini_panel", None)

        panel_visible = bool(
            getattr(self, "file_tree_visible", False)
            and panel_container is not None
            and self._is_grid_managed(panel_container)
        )
        terminal_visible = bool(terminal is not None and self._is_grid_managed(terminal))
        gemini_visible = bool(gemini is not None and self._is_grid_managed(gemini))

        editor_weight = self._EDITOR_ROW_WEIGHT
        terminal_weight = self._TERMINAL_ROW_WEIGHT if terminal_visible else 0
        gemini_weight = self._GEMINI_ROW_WEIGHT if gemini_visible else 0
        if not terminal_visible:
            editor_weight += self._TERMINAL_ROW_WEIGHT
        if not gemini_visible:
            editor_weight += self._GEMINI_ROW_WEIGHT

        content.grid_rowconfigure(0, weight=editor_weight)
        content.grid_rowconfigure(1, weight=terminal_weight)
        content.grid_rowconfigure(2, weight=gemini_weight)

        content.grid_columnconfigure(0, weight=0, minsize=self._SIDEBAR_MINSIZE)
        content.grid_columnconfigure(
            1,
            weight=0,
            minsize=self._PANEL_CONTAINER_MINSIZE if panel_visible else 0,
        )
        content.grid_columnconfigure(2, weight=1)

    def _ensure_panel_container_visible(self) -> None:
        """Asegura que la columna de paneles laterales sea visible y actualiza pesos."""
        if not self.file_tree_visible or not self._is_grid_managed(self.panel_container):
            self.panel_container.grid()
            self.file_tree_visible = True
        self._refresh_layout_weights()

    def toggle_file_tree(self):
        if self.file_tree_visible and self._is_grid_managed(self.panel_container):
            self.panel_container.grid_remove()
            self.file_tree_visible = False
        else:
            self.panel_container.grid()
            self.file_tree_visible = True
        self._refresh_layout_weights()
    
    def show_explorer(self):
        """Show explorer panel."""
        self._hide_all_panels()
        self.explorer_panel.grid(row=0, column=0, rowspan=3, sticky="nsew")
        self.current_panel = self.explorer_panel
        self._ensure_panel_container_visible()
    
    def show_search(self):
        """Show search panel."""
        self._hide_all_panels()
        self.search_panel.grid(row=0, column=0, rowspan=3, sticky="nsew")
        self.current_panel = self.search_panel
        self._ensure_panel_container_visible()
            
    def show_task_runner(self):
        """Show a dialog to run workspace tasks."""
        if not hasattr(self, 'task_runner'):
            return
            
        tasks = self.task_runner.get_task_labels()
        if not tasks:
            from tkinter import messagebox
            messagebox.showinfo("Tasks", "No tasks.json found or no valid tasks defined in current workspace.")
            return
            
        # Create a simple dialog for now (can be upgraded to a Command Palette later)
        dialog = ctk.CTkToplevel(self)
        dialog.title("Run Task")
        dialog.geometry("400x300")
        dialog.transient(self)
        
        # Center dialog
        x = self.winfo_x() + (self.winfo_width() - 400) // 2
        y = self.winfo_y() + (self.winfo_height() - 300) // 2
        dialog.geometry(f"+{x}+{y}")
        
        listbox = tk.Listbox(dialog, font=("Segoe UI", 11), bg="#252526", fg="#FFFFFF", selectbackground="#094771")
        listbox.pack(fill="both", expand=True, padx=10, pady=10)
        
        for task in tasks:
            listbox.insert(tk.END, task)
            
        def on_select(event=None):
            selection = listbox.curselection()
            if selection:
                task_label = listbox.get(selection[0])
                self.task_runner.execute_task(task_label)
                dialog.destroy()
                
        listbox.bind("<Double-1>", on_select)
        listbox.bind("<Return>", on_select)
        
        # Auto select first
        if tasks:
            listbox.selection_set(0)
            listbox.focus_set()
            
    def open_folder(self):
        """Open a single directory as the workspace."""
        folder_path = filedialog.askdirectory()
        if folder_path:
            # Save current session before switching
            if hasattr(self, 'session_manager'):
                self.session_manager.save_session()
            self.workspace_manager.clear()
            self.workspace_manager.add_folder(folder_path)
            # Restore session for the new workspace
            if hasattr(self, 'session_manager'):
                self.after(300, lambda: self.session_manager.restore_session(initial=False))
            
    def add_folder_to_workspace(self):
        """Add a directory to the current workspace roots."""
        folder_path = filedialog.askdirectory()
        if folder_path:
            self.workspace_manager.add_folder(folder_path)
            
    def open_workspace(self):
        """Load a .nano-workspace file."""
        file_path = filedialog.askopenfilename(
            defaultextension=".nano-workspace", 
            filetypes=[("Workspace Config", "*.nano-workspace")]
        )
        if file_path:
            self.workspace_manager.load_workspace(file_path)
            
    def save_workspace_as(self):
        """Save workspace to a .nano-workspace file."""
        file_path = filedialog.asksaveasfilename(
            defaultextension=".nano-workspace", 
            filetypes=[("Workspace Config", "*.nano-workspace")]
        )
        if file_path:
            self.workspace_manager.save_workspace(file_path)
            
    def close_workspace(self):
        """Clear the current workspace cleanly."""
        # Save current session before closing
        if hasattr(self, 'session_manager'):
            self.session_manager.save_session()
        self.workspace_manager.clear()
        # Reset terminal working directory to home
        if hasattr(self, 'terminal'):
            import os
            self.terminal.cwd = os.path.expanduser("~")
            self.terminal._write_prompt()
    
    def show_source_control(self):
        """Show source control panel."""
        self._hide_all_panels()
        self.source_panel.grid(row=0, column=0, rowspan=3, sticky="nsew")
        self.current_panel = self.source_panel
        self._ensure_panel_container_visible()
    
    def show_run_debug(self):
        """Show run and debug panel."""
        self._hide_all_panels()
        self.run_panel.grid(row=0, column=0, rowspan=3, sticky="nsew")
        self.current_panel = self.run_panel
        self._ensure_panel_container_visible()
    
    def show_ai_assistant(self):
        """Show AI assistant panel."""
        self._hide_all_panels()
        self.ai_panel.grid(row=0, column=0, rowspan=3, sticky="nsew")
        self.current_panel = self.ai_panel
        self._ensure_panel_container_visible()
    
    def show_extensions(self):
        """Show extensions panel."""
        self._hide_all_panels()
        self.extensions_panel.grid(row=0, column=0, rowspan=3, sticky="nsew")
        self.current_panel = self.extensions_panel
        self._ensure_panel_container_visible()
    
    def show_tests(self):
        """Show the Test Explorer panel."""
        self._hide_all_panels()
        self.test_explorer.grid(row=0, column=0, rowspan=3, sticky="nsew")
        self.current_panel = self.test_explorer
        self._ensure_panel_container_visible()

    def _poll_plugins(self):
        manager = getattr(self, "plugin_manager", None)
        if manager is not None:
            manager.poll()
        self.after(2000, self._poll_plugins)

    def _on_window_focus_in(self, event=None) -> None:
        """Comprobar cambios externos cuando la ventana principal recupera el foco."""
        if event is None or getattr(event, "widget", None) is self:
            self.check_external_changes()

    def _poll_external_changes(self) -> None:
        """Programar comprobación periódica de archivos modificados en disco."""
        self.check_external_changes()
        try:
            self._external_poll_after = self.after(2000, self._poll_external_changes)
        except (tk.TclError, RuntimeError):
            self._external_poll_after = None

    def check_external_changes(self, background: bool = True) -> None:
        """Detectar cambios externos en pestañas abiertas sin bloquear la UI."""
        if getattr(self, "_closing", False):
            return
        if getattr(self, "_external_check_inflight", False):
            return
        tab_manager = getattr(self, "tab_manager", None)
        if tab_manager is None:
            return
        entries = [
            (tab, tab.file_path, getattr(tab, "disk_signature", None), bool(tab.modified))
            for tab in list(tab_manager.tabs)
            if getattr(tab, "file_path", None)
        ]
        if not entries:
            return

        self._external_check_inflight = True
        if not background:
            try:
                results = scan_tabs_for_external_changes(entries)
            except Exception:
                logger.exception("Error comprobando cambios externos")
                self._external_check_inflight = False
                return
            self._apply_external_changes(results)
            return

        def worker() -> None:
            try:
                results = scan_tabs_for_external_changes(entries)
            except Exception:
                logger.exception("Error comprobando cambios externos")
                results = []
            # Solo se comparte estado por cola; el hilo de Tk drena el resultado.
            self._external_results.put(results)

        threading.Thread(target=worker, daemon=True).start()
        try:
            self._external_drain_after = self.after(50, self._drain_external_results)
        except (tk.TclError, RuntimeError):
            self._external_check_inflight = False

    def _drain_external_results(self) -> None:
        """Aplicar en el hilo de Tk los resultados escaneados en segundo plano."""
        self._external_drain_after = None
        if getattr(self, "_closing", False):
            self._external_check_inflight = False
            return
        try:
            results = self._external_results.get_nowait()
        except queue.Empty:
            if getattr(self, "_external_check_inflight", False):
                try:
                    self._external_drain_after = self.after(
                        50, self._drain_external_results
                    )
                except (tk.TclError, RuntimeError):
                    self._external_check_inflight = False
            return
        self._apply_external_changes(results)

    def _tab_has_unsaved_changes(self, tab) -> bool:
        """Comprobar si la pestaña tiene ediciones locales, incluso sin flag modified."""
        if getattr(tab, "modified", False):
            return True
        tab_manager = getattr(self, "tab_manager", None)
        if tab_manager is None:
            return False
        tabs = getattr(tab_manager, "tabs", None)
        current_index = getattr(tab_manager, "current_tab_index", -1)
        if (
            not isinstance(current_index, int)
            or not tabs
            or not (0 <= current_index < len(tabs))
            or tabs[current_index] is not tab
        ):
            return False
        text_area = getattr(tab_manager, "text_area", None)
        if text_area is None:
            return False
        try:
            return text_area.get("1.0", "end-1c") != getattr(tab, "content", "")
        except (tk.TclError, AttributeError, RuntimeError):
            return False

    def _notify_external_conflict(self, tab, index: int, signature) -> None:
        """Avisar una vez por firma externa sin sobrescribir cambios locales."""
        if getattr(tab, "external_conflict_signature", None) == signature:
            return
        tab.external_conflict_signature = signature
        name = os.path.basename(tab.file_path)
        self._show_user_notification(
            f"Conflicto externo: '{name}' cambió en disco y tiene cambios sin guardar.",
            "warning",
        )
        if index == self.tab_manager.current_tab_index and hasattr(self, "status_bar"):
            self.status_bar.set_file_path(
                f"Conflicto externo (cambios sin guardar): {tab.file_path}"
            )

    def _apply_external_changes(self, results: list[dict]) -> None:
        """Aplicar resultados del escaneo de disco en el hilo de Tkinter."""
        self._external_check_inflight = False
        if getattr(self, "_closing", False):
            return
        tab_manager = getattr(self, "tab_manager", None)
        if tab_manager is None:
            return

        for result in results:
            tab = result.get("token")
            if tab not in tab_manager.tabs:
                continue
            if tab.file_path != result.get("path"):
                continue

            index = tab_manager.tabs.index(tab)
            status = result.get("status")
            signature = result.get("signature")
            snapshot_signature = result.get("snapshot_signature")
            if getattr(tab, "disk_signature", None) != snapshot_signature:
                # La pestaña se guardó/recargó mientras el escaneo estaba en vuelo.
                continue

            if status == "baseline":
                if getattr(tab, "disk_signature", None) is None:
                    tab.disk_signature = signature
                tab.external_missing_notified = False
            elif status == "unchanged":
                tab.external_missing_notified = False
                if getattr(tab, "external_conflict_signature", None) is not None:
                    tab.external_conflict_signature = None
            elif status == "reload":
                if self._tab_has_unsaved_changes(tab):
                    self._notify_external_conflict(tab, index, signature)
                    continue
                tab_manager.reload_tab(index, result["content"], signature=signature)
                if index == tab_manager.current_tab_index:
                    if hasattr(self, "status_bar"):
                        self.status_bar.set_file_path(f"Recargado desde disco: {tab.file_path}")
                    self.update_status_bar()
            elif status == "conflict":
                tab.external_missing_notified = False
                if not self._tab_has_unsaved_changes(tab):
                    continue
                self._notify_external_conflict(tab, index, signature)
            elif status in ("missing", "unreadable"):
                if not getattr(tab, "external_missing_notified", False):
                    tab.external_missing_notified = True
                    name = os.path.basename(tab.file_path)
                    detail = (
                        "ya no está disponible"
                        if status == "missing"
                        else "no se pudo leer"
                    )
                    self._show_user_notification(
                        f"El archivo '{name}' {detail} en disco.",
                        "warning",
                    )

    def _on_workspace_snippets_changed(self, folders=None) -> None:
        self._reload_snippet_libraries(folders)

    def _reload_snippet_libraries(self, folders=None) -> None:
        """Recargar builtin + snippets del workspace activo."""
        folders = folders or getattr(self.workspace_manager, "folders", None)
        root = folders[0] if folders else self._workspace_root_or_neutral()
        manager = SnippetManager()
        manager.load_builtin()
        manager.load_user_snippets(root)
        self.tab_manager.text_area.snippet_manager = manager

    def import_vscode_snippets(self) -> None:
        """Importar un archivo `code-snippets` de VSCode al workspace."""
        path = filedialog.askopenfilename(
            title="Importar snippets de VSCode",
            filetypes=[("JSON", "*.json *.code-snippets")],
        )
        if not path:
            return
        folders = getattr(self.workspace_manager, "folders", None)
        root = folders[0] if folders else self._workspace_root_or_neutral()
        try:
            count = install_vscode_snippets_from_file(
                path, root, self.tab_manager.text_area.snippet_manager
            )
        except (OSError, ValueError) as exc:
            self.feedback.show_error(f"No se pudieron importar los snippets: {exc}")
            return
        self.feedback.show_success(f"{count} snippets importados")

    def run_coverage(self):
        """Generate and display coverage for the current file."""
        root = self._workspace_root_or_neutral()
        json_file = os.path.join(root, ".nano", "coverage.json")
        if not CoverageReader.available():
            self.status_bar.configure(text="coverage.py no disponible")
            return
        if not CoverageReader.run(root, json_file=json_file):
            self.status_bar.configure(text="No se pudo generar la cobertura")
            return
        self.show_coverage()

    def show_coverage(self):
        """Highlight coverage of the file currently open in the editor."""
        root = self._workspace_root_or_neutral()
        json_file = os.path.join(root, ".nano", "coverage.json")
        data = CoverageReader.load(json_file)
        tab = self.tab_manager.get_current_tab()
        path = getattr(tab, "file_path", None) if tab else None
        clear_coverage(self.tab_manager.text_area)
        if not path:
            return
        covered, missing = data.lines_for(path)
        total = apply_coverage(self.tab_manager.text_area, covered, missing)
        self.status_bar.configure(text=f"Cobertura: {len(covered)} líneas ({total} marcadas)")

    def show_settings(self):
        """Show settings panel."""
        self._hide_all_panels()
        self.settings_panel.grid(row=0, column=0, rowspan=3, sticky="nsew")
        self.current_panel = self.settings_panel
        self._ensure_panel_container_visible()
    
    def show_agent(self):
        """Show Agent panel."""
        self._hide_all_panels()
        self.agent_panel.grid(row=0, column=0, rowspan=3, sticky="nsew")
        self.current_panel = self.agent_panel
        self._ensure_panel_container_visible()

    def show_account(self):
        """Show account info."""
        messagebox.showinfo("Account", "NanoEditor v3.0\nAccount management coming soon...")
    
    def _hide_all_panels(self):
        """Hide all side panels."""
        for panel in [self.explorer_panel, self.search_panel, self.source_panel,
                      self.run_panel, self.ai_panel, self.extensions_panel, self.settings_panel,
                      self.agent_panel, self.test_explorer]:
            panel.grid_remove()

    def toggle_terminal(self):
        if self._is_grid_managed(self.terminal):
            self.terminal.grid_remove()
        else:
            self.terminal.grid()
        self._refresh_layout_weights()

    def toggle_gemini(self):
        if self._is_grid_managed(self.gemini_panel):
            self.gemini_panel.grid_remove()
        else:
            self.gemini_panel.grid()
        self._refresh_layout_weights()

    def open_find_replace_window(self):
        FindReplaceWindow(self, self.tab_manager.text_area).grab_set()

    def set_theme(self, theme):
        ctk.set_appearance_mode(theme)
        # Update file tree theme
        if hasattr(self, 'file_tree'):
            self.file_tree.update_tree_theme()

    def set_syntax_theme(self, theme):
        """Update syntax highlighting theme."""
        print(f"[DEBUG] App: Setting syntax theme to: {theme}")
        self.tab_manager.text_area.set_syntax_theme(theme)

    def update_font_size(self, size, family=None):
        """
        Updates the font size/family of the editor text area and synchronizes line numbers.
        
        Args:
            size (int): The new font size in pixels.
            family (str | None): Font family name. Falls back to settings panel.
        """
        if family is None and hasattr(self, "settings_panel") and hasattr(self.settings_panel, "font_family_var"):
            family = self.settings_panel.font_family_var.get()
        family = family or "monospace"
        self.tab_manager.text_area.configure(font=(family, size))
        if self.tab_manager.line_numbers:
            self.tab_manager.line_numbers.redraw()

    def save_file(self):
        tab = self.tab_manager.get_current_tab()
        if not tab or not tab.file_path:
            self.save_file_as()
            return
        
        # Validate file path
        if not isinstance(tab.file_path, str) or not tab.file_path.strip():
            messagebox.showerror("Error", "Invalid file path")
            return
        
        try:
            content = self.tab_manager.text_area.get("1.0", "end-1c")
            
            # Create backup before saving
            if os.path.exists(tab.file_path):
                backup_path = tab.file_path + ".bak"
                try:
                    shutil.copy2(tab.file_path, backup_path)
                except (OSError, IOError, PermissionError):
                    pass  # Backup is optional
            
            with open(tab.file_path, "w", encoding="utf-8") as f:
                f.write(content)
                f.flush()
                signature = signature_from_stat(os.fstat(f.fileno()))
            
            tab.modified = False
            tab.content = content
            if hasattr(tab, "record_disk_state"):
                tab.record_disk_state(signature)
            self.tab_manager.update_tab_title()
            self.status_bar.set_file_path(f"Saved: {tab.file_path}")
            logger.info(f"Saved: {tab.file_path}")
            self.feedback.show_success("File saved")
        except PermissionError:
            logger.error(f"Permission denied: {tab.file_path}")
            self.feedback.show_error("Permission denied")
            messagebox.showerror("Error", f"Permission denied: {tab.file_path}")
        except OSError as e:
            logger.error(f"Cannot save: {e}")
            messagebox.showerror("Error", f"Cannot save file: {e}")
        except Exception as e:
            logger.exception(f"Unexpected error: {e}")
            messagebox.showerror("Error", f"Unexpected error: {e}")

    def save_file_as(self):
        file_path = filedialog.asksaveasfilename()
        if file_path:
            tab = self.tab_manager.get_current_tab()
            if tab:
                tab.file_path = file_path
                self.save_file()

    def update_status_bar(self, event: Optional[tk.Event] = None) -> None:
        try:
            cursor_pos = self.tab_manager.text_area.index(ctk.INSERT)
            line, col = cursor_pos.split('.')
            self.status_bar.set_line_col(line, int(col) + 1)
        except (tk.TclError, ValueError, AttributeError):
            pass

    def run_current_file(self) -> None:
        tab = self.tab_manager.get_current_tab()
        if not tab or not tab.file_path:
            messagebox.showwarning("No File", "Save file first")
            return

        self.save_file()
        self.run_program(tab.file_path)

    def run_program(self, program: str, args=None, cwd=None) -> None:
        """Run a program in the integrated terminal.

        Args:
            program: Path of the program to run.
            args: Extra command line arguments.
            cwd: Working directory for the execution.
        """
        if not program:
            return

        path = program
        if not os.path.isabs(path):
            path = os.path.join(cwd or self._workspace_root_or_neutral(), path)

        if not os.path.isfile(path):
            logger.error(f"File not found: {path}")
            messagebox.showerror("Error", "File does not exist")
            return

        ext = os.path.splitext(path)[1]

        # Sanitized commands using list format (prevents injection)
        commands = {
            ".py": ["python3"],
            ".js": ["node"],
            ".sh": ["bash"]
        }

        runner = commands.get(ext)
        if not runner:
            logger.warning(f"No runner for: {ext}")
            messagebox.showinfo("Run", f"No runner for {ext}")
            return

        if cwd and os.path.isdir(cwd):
            self.terminal.set_working_directory(cwd)

        cmd_list = runner + [path] + [str(a) for a in (args or [])]
        # Convert list to shell command string safely
        cmd = " ".join(shlex.quote(arg) for arg in cmd_list)
        logger.info(f"Running: {cmd}")
        self.feedback.show_info("Running file...")
        self.terminal.run_command(cmd)

    def _on_debug_output(self, line: str):
        """Callback from ExecutionController: forward pdb output to debug panel."""
        try:
            if hasattr(self, 'debug_panel_view'):
                self.after(0, lambda: self.debug_panel_view.append_output(line))
        except Exception:
            pass

    def _on_debug_line_change(self, line: int):
        """Callback from ExecutionController: execution paused at a line."""
        try:
            if not hasattr(self, 'debug_panel_view'):
                return

            def _refresh():
                self.debug_panel_view.highlight_current_line(line)
                self.debug_panel_view.request_debug_data()

            self.after(0, _refresh)
        except Exception:
            pass

    def _on_debug_capture(self, kind: str, text: str):
        """Callback from ExecutionController: captured variables/call stack."""
        try:
            if not hasattr(self, 'debug_panel_view'):
                return
            panel = self.debug_panel_view
            if kind.startswith("variables"):
                scope = kind.split(":", 1)[1] if ":" in kind else "local"
                self.after(0, lambda s=scope: panel.set_variables_text(text, s))
            elif kind == "call_stack":
                self.after(0, lambda: panel.set_call_stack_text(text))
            elif kind.startswith("expression:"):
                expression = kind.split(":", 1)[1]
                self.after(0, lambda e=expression: panel.set_watch_result(e, text))
        except Exception:
            pass

    def show_rename_dialog(self):
        """Trigger rename symbol dialog."""
        text_area = self.tab_manager.text_area
        if not text_area: return
        file_path = self.tab_manager.get_current_tab().file_path or "untitled.py"
        
        # Determine position
        idx = text_area.index("insert")
        line, col = map(int, idx.split('.'))
        code = text_area.get("1.0", "end-1c")
        
        # Basic word extraction around cursor
        word_start = text_area.index(f"{idx} wordstart")
        word_end = text_area.index(f"{idx} wordend")
        current_word = text_area.get(word_start, word_end).strip()
        
        if not current_word or not current_word.isidentifier():
            from tkinter import messagebox
            messagebox.showinfo("Rename", "Cursor must be on a valid symbol/identifier.")
            return
            
        RenameDialog(self, self, current_word, code, line, col, file_path)

    def extract_method(self):
        """Trigger extract method functionality."""
        text_area = self.tab_manager.text_area
        if not text_area: return
        try:
            sel_first = text_area.index("sel.first")
            sel_last = text_area.index("sel.last")
            start_line = int(sel_first.split('.')[0])
            end_line = int(sel_last.split('.')[0])
            if sel_last.split('.')[1] == '0' and end_line > start_line:
                end_line -= 1
        except Exception:
            from tkinter import messagebox
            messagebox.showinfo("Extract Method", "Please select lines to extract.")
            return

        code = text_area.get("1.0", "end-1c")
        extractor = Extractor()
        
        from tkinter import simpledialog, messagebox
        func_name = simpledialog.askstring("Extract Method", "New function name:", initialvalue="extracted_function")
        if not func_name: return
        
        result = extractor.extract_method(code, start_line, end_line, func_name)
        if not result:
            messagebox.showerror("Extract Method", "Failed to extract method.")
            return
            
        # Apply changes
        text_area.delete(f"{start_line}.0", f"{end_line}.end")
        text_area.insert(f"{start_line}.0", result.call_statement)
        
        # Insert function def at top or before context (simplistic placement for now: at top)
        # Better: above the current class/method, but top is safest.
        text_area.insert("1.0", result.function_def + "\n\n")
        
        if hasattr(self.app, 'feedback'):
            self.app.feedback.show_success(f"Method {func_name} extracted")

    def extract_variable(self):
        """Trigger extract variable functionality."""
        text_area = self.tab_manager.text_area
        if not text_area: return
        try:
            sel_first = text_area.index("sel.first")
            sel_last = text_area.index("sel.last")
            start_line, start_col = map(int, sel_first.split('.'))
            end_line, end_col = map(int, sel_last.split('.'))
        except Exception:
            from tkinter import messagebox
            messagebox.showinfo("Extract Variable", "Please select an expression to extract.")
            return

        code = text_area.get("1.0", "end-1c")
        extractor = Extractor()
        
        from tkinter import simpledialog, messagebox
        var_name = simpledialog.askstring("Extract Variable", "New variable name:", initialvalue="extracted_var")
        if not var_name: return
        
        result = extractor.extract_variable(code, start_line, end_line, start_col, end_col, var_name)
        if not result:
            messagebox.showerror("Extract Variable", "Failed to extract variable. Ensure exactly a valid expression is selected.")
            return
            
        # Apply changes
        # Replace the selected block with modified code
        yview = text_area.yview()
        text_area.delete("1.0", "end")
        text_area.insert("1.0", result.modified_code)
        
        # Insert the assignment statement before the line where the extraction occurred
        text_area.insert(f"{start_line}.0", result.assignment_statement)
        text_area.yview_moveto(yview[0])
        
        if hasattr(self.app, 'feedback'):
            self.app.feedback.show_success(f"Variable {var_name} extracted")

    def move_to_file(self):
        """Trigger move to file functionality."""
        text_area = self.tab_manager.text_area
        if not text_area: return
        tab = self.tab_manager.get_current_tab()
        source_file = tab.file_path
        
        if not source_file:
            from tkinter import messagebox
            messagebox.showinfo("Move to File", "Please save the current file first.")
            return
            
        try:
            sel_first = text_area.index("sel.first")
            sel_last = text_area.index("sel.last")
            start_line = int(sel_first.split('.')[0])
            end_line = int(sel_last.split('.')[0])
            if sel_last.split('.')[1] == '0' and end_line > start_line:
                end_line -= 1
        except Exception:
            from tkinter import messagebox
            messagebox.showinfo("Move to File", "Please select a block (class/function) to move.")
            return

        from tkinter import filedialog, messagebox
        # Start looking in the same folder as the current file
        initial_dir = os.path.dirname(source_file)
        target_file = filedialog.asksaveasfilename(
            initialdir=initial_dir,
            title="Select Target File",
            defaultextension=".py",
            filetypes=[("Python Files", "*.py"), ("All Files", "*.*")]
        )
        if not target_file: return
        
        if target_file == source_file:
            messagebox.showerror("Move to File", "Source and target files cannot be the same.")
            return
            
        project_root = self._workspace_root_or_neutral()
        mover = Mover()
        result = mover.move_to_file(project_root, source_file, target_file, start_line, end_line)
        
        if not result:
            messagebox.showerror("Move to File", "Failed to move block. Ensure a valid class or function is selected.")
            return
            
        # Try to apply to editor first, then write target file
        # Check if the target file is open in another tab
        is_target_open = False
        target_tab = None
        for i, t in enumerate(self.tab_manager.tabs):
            if t.file_path == target_file:
                is_target_open = True
                target_tab = t
                break
                
        # Write to target file directly
        try:
            with open(target_file, 'w', encoding='utf-8') as f:
                f.write(result.target_file_content)
        except OSError as e:
            messagebox.showerror("Move to File", f"Error saving new file: {e}")
            return
            
        # Update source editor view
        yview = text_area.yview()
        text_area.delete("1.0", "end")
        text_area.insert("1.0", result.source_file_content)
        text_area.yview_moveto(yview[0])
        
        # Mark source as modified
        tab.modified = True
        self.tab_manager.update_tab_title()
        
        # If target tab was already open, reload it
        if is_target_open and target_tab:
            # Simple reload approach:
            pass # Ideally refresh the tab content, skipping for PoC to avoid complexity 
            
        if hasattr(self.app, 'feedback'):
            self.app.feedback.show_success(f"Moved {result.symbol_name} to {os.path.basename(target_file)}")

    def _on_debug_finished(self):
        """Callback when debug session ends."""
        try:
            self.after(0, lambda: self.debug_panel_view._set_debug_buttons(False))
            if hasattr(self, 'feedback'):
                self.after(0, lambda: self.feedback.show_info("Debug session ended"))
        except Exception:
            pass

    def show_about(self):
        AboutWindow(self)

    def show_shortcuts(self):
        ShortcutsWindow(self)

    def _get_project_context(self) -> str:
        """Gathers and returns the project context string."""
        # Determine project root from file tree (prioritize) or workspace
        project_root = self._workspace_root_or_neutral()
        if hasattr(self, 'file_tree') and self.file_tree and self.file_tree.current_path:
             project_root = self.file_tree.current_path
             
        context_builder = ProjectContext(self.tab_manager, self.file_tree, project_root)
        return context_builder.gather_context_for_ai()

    def _get_selected_text(self) -> str:
        """Get selected text or all text if nothing is selected."""
        try:
             # Check if there's a selection
            if self.tab_manager.text_area.tag_ranges("sel"):
                return self.tab_manager.text_area.get("sel.first", "sel.last")
            else:
                # Get current line if cursor is on it
                cursor_pos = self.tab_manager.text_area.index(ctk.INSERT)
                line_num = cursor_pos.split('.')[0]
                return self.tab_manager.text_area.get(f"{line_num}.0", f"{line_num}.end")
        except (tk.TclError, AttributeError, ValueError):
            # Fallback to entire content
            try:
                return self.tab_manager.text_area.get("1.0", "end-1c")
            except (tk.TclError, AttributeError):
                return ""

    def has_text_selected(self):
        """Check if there's any text selected in the editor."""
        try:
            # Targeted check on internal textbox
            text_widget = self.tab_manager.text_area
            if hasattr(text_widget, "_textbox"):
                text_widget = text_widget._textbox
            
            if text_widget.tag_ranges("sel"):
                return True
            return False
        except Exception:
            return False

    def edit_command(self, name: str):
        """Ejecutar un comando de edición (T-108) sobre el editor activo."""
        try:
            editor = self.tab_manager.text_area
            callback = getattr(editor, "_edit_command", None)
            if callback:
                callback(name)
        except Exception as exc:
            logger.error(f"Error executing edit command '{name}': {exc}")
        return "break"

    def select_all(self, event=None):
        """Select all text in the current editor."""
        try:
            text_widget = self.tab_manager.text_area
            if hasattr(text_widget, "_textbox"):
                text_widget = text_widget._textbox
            
            text_widget.tag_add("sel", "1.0", "end")
            text_widget.focus_set()
            return "break"
        except Exception as e:
            logger.error(f"Error selecting all text: {e}")
            return "break"

    def copy_text(self, event=None):
        """Copy selected text to clipboard."""
        try:
            text_area = self.tab_manager.text_area
            # Use internal textbox if available
            text_widget = text_area._textbox if hasattr(text_area, "_textbox") else text_area

            if self.has_text_selected():
                try:
                    selected_text = text_widget.get("sel.first", "sel.last")
                    if selected_text:
                        self.clipboard_clear()
                        self.clipboard_append(selected_text)
                        self.feedback.show_success("Text copied")
                        return "break"
                except tk.TclError:
                    pass
            
            self.feedback.show_warning("No text selected")
        except Exception as e:
            logger.error(f"Error copying text: {e}")
            self.feedback.show_error("Failed to copy")
        return "break"

    def cut_text(self, event=None):
        """Cut selected text to clipboard."""
        try:
            text_area = self.tab_manager.text_area
            # Use internal textbox if available
            text_widget = text_area._textbox if hasattr(text_area, "_textbox") else text_area

            if self.has_text_selected():
                try:
                    selected_text = text_widget.get("sel.first", "sel.last")
                    if selected_text:
                        self.clipboard_clear()
                        self.clipboard_append(selected_text)
                        
                        # Use internal widget delete to be precise
                        text_widget.delete("sel.first", "sel.last")
                        
                        self.feedback.show_success("Text cut")
                        return "break"
                except tk.TclError:
                    pass

            self.feedback.show_warning("No text selected")
        except Exception as e:
            logger.error(f"Error cutting text: {e}")
            self.feedback.show_error("Failed to cut")
        return "break"

    def paste_text(self, event=None):
        """Paste text from clipboard."""
        try:
            text_area = self.tab_manager.text_area
            # Use internal textbox if available
            text_widget = text_area._textbox if hasattr(text_area, "_textbox") else text_area

            try:
                clipboard_text = self.clipboard_get()
            except tk.TclError:
                clipboard_text = ""

            if not clipboard_text:
                self.feedback.show_warning("Clipboard is empty")
                return "break"

            if self.has_text_selected():
                try:
                    insert_pos = text_widget.index("sel.first")
                    text_widget.delete("sel.first", "sel.last")
                    text_widget.insert(insert_pos, clipboard_text)
                except tk.TclError:
                    text_widget.insert(ctk.INSERT, clipboard_text)
            else:
                text_widget.insert(ctk.INSERT, clipboard_text)

            # Ensure visibility
            text_widget.see(ctk.INSERT)
            self.feedback.show_success("Text pasted")
            return "break"

        except Exception as e:
            logger.error(f"Error pasting text: {e}")
            self.feedback.show_error("Failed to paste")
        return "break"

    def open_project_search(self, search_options=None):
        """
        Opens the project-wide search window.
        
        Args:
            search_options (dict, optional): Initial search configuration containing 
                'query', 'case_sensitive', 'whole_word', and 'use_regex'.
        """
        tab = self.tab_manager.get_current_tab()
        if tab and tab.file_path:
            workspace = os.path.dirname(tab.file_path)
        else:
            workspace = self._workspace_root_or_neutral()
        ProjectSearchWindow(self, workspace, self.open_file_at_line, search_options).grab_set()

    def open_file_at_line(self, file_path, line_num=1):
        self.open_file(file_path)
        try:
            self.tab_manager.text_area.mark_set(ctk.INSERT, f"{line_num}.0")
            self.tab_manager.text_area.see(f"{line_num}.0")
            self.tab_manager.text_area.tag_remove("highlight", "1.0", "end")
            self.tab_manager.text_area.tag_add("highlight", f"{line_num}.0", f"{line_num}.end")
            self.tab_manager.text_area.tag_config("highlight", background="#3B8ED0")
            self.tab_manager.text_area.after(1500, lambda: self.tab_manager.text_area.tag_remove("highlight", "1.0", "end"))
        except (tk.TclError, AttributeError):
            pass

    def handle_goto_definition(self):
        if not self.goto_def.goto_definition():
            self.status_bar.set_file_path("No definition found")

    def find_references(self):
        references = self.goto_def.find_symbol_references()
        if references:
            ReferencesWindow(self, references)
        else:
            messagebox.showinfo("Referencias", "No se encontraron referencias para este símbolo.")

    def _detect_language(self) -> str:
        tab = self.tab_manager.get_current_tab()
        if not tab or not tab.file_path:
            return "Python"
        ext_map = {".py": "Python", ".js": "JavaScript", ".java": "Java", ".cpp": "C++", ".go": "Go"}
        ext = os.path.splitext(tab.file_path)[1]
        return ext_map.get(ext, "Python")

    def _insert_text_at_cursor(self, text: str) -> None:
        try:
            self.tab_manager.text_area.insert(ctk.INSERT, text)
        except tk.TclError:
            pass

    def _restore_session(self):
        """Restore previous session (called after UI is ready)."""
        try:
            self.session_manager.restore_session(initial=True)
        except Exception as e:
            logger.error(f"Session restore failed: {e}")

    def _on_close(self):
        """Handle window close: save session and exit."""
        self._closing = True
        for attr in ("_external_poll_after", "_external_drain_after"):
            after_id = getattr(self, attr, None)
            if after_id is not None:
                try:
                    self.after_cancel(after_id)
                except (tk.TclError, RuntimeError):
                    pass
                setattr(self, attr, None)
        try:
            self.session_manager.save_session()
        except Exception as e:
            logger.error(f"Session save failed: {e}")
        self.destroy()



if __name__ == "__main__":
    app = App()
    app.mainloop()
