import customtkinter
import json
import os
import re
import threading
from pathlib import Path
from typing import Callable, Optional
from ai.agent import AIAgent
from ai.task_plan import load_plan
from ai.utils import process_ai_code_output
from core.syntax_highlighter import SyntaxHighlighter
from event_bus import Events, event_bus
from ui.artifact_viewer import ArtifactViewer
from ui.methodology_window import MethodologyWindow
from ui.opencode_catalog_window import OpenCodeCatalogWindow
from ui.task_progress import progress_snapshot, step_color, step_label

class AgentPanel(customtkinter.CTkFrame):
    """
    Panel for the Autonomous Agent (Nano-Agent).
    Visualizes the ReAct loop: Goal -> Thoughts -> Actions -> Results.
    """
    def __init__(self, master, app=None, **kwargs):
        super().__init__(master, **kwargs)
        self.app = app
        self.agent = AIAgent()
        self.is_running = False
        self.thread = None
        self._thinking_label = None
        self._thinking_text = ""
        self.current_step = None
        self.plan_path = ""
        self._artifact_window = None
        self._catalog_window = None
        self._catalog_refreshing = False
        event_bus.subscribe(Events.ARTIFACT_READY, self._on_artifact_ready)
        event_bus.subscribe(Events.CODE_REVIEWED, self._on_code_reviewed)
        event_bus.subscribe(Events.OPENCODE_CATALOG_RELOADED, self._on_catalog_reloaded)
        event_bus.subscribe(Events.OPENCODE_SKILLS_AUTO, self._on_skills_auto)

        # --- Layout ---
        self.grid_rowconfigure(0, weight=1) # Content
        self.grid_rowconfigure(1, weight=0) # Progress
        self.grid_rowconfigure(2, weight=0) # Input
        self.grid_columnconfigure(0, weight=1)

        # 1. Trace Area (Scrollable)
        self.trace_view = customtkinter.CTkScrollableFrame(
            self,
            fg_color=("#FFFFFF", "#1E1E1E"),
            scrollbar_button_color=("#CCCCCC", "#3E3E3E"),
            scrollbar_button_hover_color=("#BBBBBB", "#4E4E4E")
        )
        self.trace_view.grid(row=0, column=0, sticky="nsew", padx=5, pady=5)

        # 2. Agentic progress panel
        self.progress_frame = customtkinter.CTkFrame(self, fg_color="transparent")
        self.progress_frame.grid(row=1, column=0, sticky="ew", padx=5, pady=(0, 2))
        self.progress_frame.grid_columnconfigure(1, weight=1)
        self.progress_label = customtkinter.CTkLabel(
            self.progress_frame,
            text="📊 Progreso: sin plan",
            font=("Segoe UI", 11, "bold"),
        )
        self.progress_label.grid(row=0, column=0, sticky="w")
        self.progress_bar = customtkinter.CTkProgressBar(self.progress_frame, height=8)
        self.progress_bar.set(0)
        self.progress_bar.grid(row=0, column=1, sticky="ew", padx=(10, 0))
        self.progress_steps = customtkinter.CTkFrame(self.progress_frame, fg_color="transparent")
        self.progress_steps.grid(row=1, column=0, columnspan=2, sticky="ew")

        # 3. Input Area
        self.input_frame = customtkinter.CTkFrame(self)
        self.input_frame.grid(row=2, column=0, sticky="ew", padx=5, pady=5)
        self.input_frame.grid_columnconfigure(0, weight=1)

        self.goal_entry = customtkinter.CTkEntry(
            self.input_frame,
            placeholder_text="Describe a complex task (e.g., 'Find and fix the bug in utils.py')...",
            height=40,
            font=("Segoe UI", 12)
        )
        self.goal_entry.grid(row=0, column=0, sticky="ew", padx=(0, 5))
        self.goal_entry.bind("<Return>", lambda e: self.start_agent())

        self.action_btn = customtkinter.CTkButton(
            self.input_frame,
            text="🚀 Start Agent",
            command=self.start_agent,
            width=100,
            height=40,
            font=("Segoe UI", 12, "bold"),
            fg_color="#107C10", # Green
            hover_color="#0E6B0E"
        )
        self.action_btn.grid(row=0, column=1, sticky="e")

        self.methodology_btn = customtkinter.CTkButton(
            self.input_frame,
            text="⚙",
            command=self.open_methodology,
            width=40,
            height=40,
            font=("Segoe UI", 14),
        )
        self.methodology_btn.grid(row=0, column=2, sticky="e", padx=(5, 0))

        self.artifact_btn = customtkinter.CTkButton(
            self.input_frame,
            text="📄",
            command=self.open_artifacts,
            width=40,
            height=40,
            font=("Segoe UI", 14),
        )
        self.artifact_btn.grid(row=0, column=3, sticky="e", padx=(5, 0))

        self.catalog_btn = customtkinter.CTkButton(
            self.input_frame,
            text="📚",
            command=self.open_catalog,
            width=40,
            height=40,
            font=("Segoe UI", 14),
        )
        self.catalog_btn.grid(row=0, column=4, sticky="e", padx=(5, 0))

        # Welcome Message
        self._add_trace_item("system", "🤖 Nano-Agent Ready.\nDescribe a task and I will perform actions to solve it.")
        
        # We removed the synchronous override of terminal_run because 
        # the agent now uses the advanced asynchronous subprocess.Popen 
        # implementation located directly in ai/tools.py

    def _current_workspace_root(self):
        workspace_root = os.getcwd()
        if self.app and hasattr(self.app, "workspace_manager") and self.app.workspace_manager.folders:
            workspace_root = self.app.workspace_manager.folders[0]
        elif self.app and hasattr(self.app, "file_tree") and self.app.file_tree.current_path:
            workspace_root = self.app.file_tree.current_path
        return workspace_root

    def open_methodology(self):
        MethodologyWindow(self, self._current_workspace_root()).grab_set()

    def open_artifacts(self):
        workspace_root = self._current_workspace_root()
        if self._artifact_window is not None and self._artifact_window.winfo_exists():
            self._artifact_window.workspace_root = Path(workspace_root)
            self._artifact_window.refresh()
            self._artifact_window.focus()
            return
        self._artifact_window = ArtifactViewer(self, workspace_root)

    def open_catalog(self):
        workspace_root = self._current_workspace_root()
        if self._catalog_window is not None and self._catalog_window.winfo_exists():
            self._catalog_window.workspace_root = Path(workspace_root)
            self._catalog_window.catalog.workspace_root = Path(workspace_root)
            self._catalog_window.refresh()
            self._catalog_window.focus()
            return
        self._catalog_window = OpenCodeCatalogWindow(self, workspace_root)

    def destroy(self):
        event_bus.unsubscribe(Events.ARTIFACT_READY, self._on_artifact_ready)
        event_bus.unsubscribe(Events.CODE_REVIEWED, self._on_code_reviewed)
        event_bus.unsubscribe(Events.OPENCODE_CATALOG_RELOADED, self._on_catalog_reloaded)
        event_bus.unsubscribe(Events.OPENCODE_SKILLS_AUTO, self._on_skills_auto)
        super().destroy()

    def _on_artifact_ready(self, path):
        def apply():
            self._add_trace_item("artifact", f"Artefacto disponible: {Path(path).name}")
            if self._artifact_window is not None and self._artifact_window.winfo_exists():
                self._artifact_window.refresh()
        self.after(0, apply)

    def _on_code_reviewed(self, payload):
        def apply():
            data = payload if isinstance(payload, dict) else {}
            path = Path(str(data.get("path", "archivo"))).name
            count = int(data.get("findings", 0) or 0)
            self._add_trace_item("code_review", f"🔍 Code review: {count} hallazgos en {path}")
        self.after(0, apply)

    def _on_catalog_reloaded(self, payload):
        def apply():
            if self._catalog_refreshing:
                return
            if self._catalog_window is not None and self._catalog_window.winfo_exists():
                self._catalog_refreshing = True
                try:
                    self._catalog_window.refresh()
                finally:
                    self._catalog_refreshing = False
        self.after(0, apply)

    def _on_skills_auto(self, payload):
        def apply():
            data = payload if isinstance(payload, dict) else {}
            names = data.get("skills", [])
            self._add_trace_item("skill_auto", "Skills automáticas: " + ", ".join(names))
        self.after(0, apply)

    def start_agent(self):
        """Start the agent loop in a thread."""
        if self.is_running: return
        
        goal = self.goal_entry.get().strip()
        if not goal: return

        self.is_running = True
        self.action_btn.configure(state="disabled", text="Running...", fg_color="#333333")
        self.goal_entry.configure(state="disabled")
        
        self.current_step = None
        self.plan_path = ""
        self.progress_label.configure(text="📊 Progreso: preparando plan...")
        self.progress_bar.set(0)
        for child in self.progress_steps.winfo_children():
            child.destroy()

        # Clear previous if desired, or keep history. Let's keep for now but add separator
        self._add_trace_item("separator", "--- New Task ---")
        self._add_trace_item("user", f"🎯 Goal: {goal}")

        # Get context
        project_context = ""
        workspace_root = ""
        if self.app:
            if hasattr(self.app, '_get_project_context'):
                project_context = self.app._get_project_context()
            if hasattr(self.app, 'workspace_manager'):
                if self.app.workspace_manager.folders:
                    workspace_root = self.app.workspace_manager.folders[0]
            elif hasattr(self.app, 'file_tree') and self.app.file_tree.current_path:
                workspace_root = self.app.file_tree.current_path

        # Run in thread
        self.thread = threading.Thread(
            target=self._run_agent_thread,
            args=(goal, project_context, workspace_root),
            daemon=True
        )
        self.thread.start()

    def _run_agent_thread(self, goal, context, workspace_root):
        """Worker thread for agent."""
        try:
            self.agent.start_task(
                user_goal=goal,
                project_context=context,
                workspace_root=workspace_root,
                callback=self._agent_callback,
                approval_callback=self._agent_approval_callback
            )
        except Exception as e:
            self._agent_callback("error", str(e))
        finally:
            self.after(0, self._reset_ui)

    def _agent_callback(self, event_type, message):
        """Callback from agent to update UI and reveal the task plan."""
        def apply():
            if event_type == "thinking":
                self._thinking_label = None
                self._thinking_text = ""
                match = re.search(r"Step\s+(\S+)", str(message))
                step_id = match.group(1).rstrip(":") if match else None
                if step_id and step_id != self.current_step:
                    self.current_step = step_id
                    self._add_step_boundary(step_id)
                    self._refresh_progress()
            if event_type == "thinking_delta":
                self._append_thinking_delta(message)
                return
            self._add_trace_item(event_type, message)
            if event_type in ("plan", "plan_updated") and message:
                self.plan_path = message
                self._refresh_progress(message)
            if event_type == "plan" and message:
                event_bus.emit(Events.FILE_OPEN_REQUEST, message)
            if event_type == "answer":
                self._refresh_progress()
        self.after(0, apply)

    def _add_step_boundary(self, step_id):
        """Marca visualmente el inicio de un nuevo paso del agente."""
        frame = customtkinter.CTkFrame(
            self.trace_view,
            fg_color=("#E8E8E8", "#2B2B2B"),
            height=24,
        )
        frame.pack(fill="x", padx=5, pady=(8, 2))
        customtkinter.CTkLabel(
            frame,
            text=f"▸ STEP {step_id}",
            font=("Segoe UI", 11, "bold"),
            text_color=("#7030A0", "#C58AF9"),
        ).pack(side="left", padx=8)
        try:
            self.trace_view._parent_canvas.yview_moveto(1.0)
        except Exception:
            pass

    def _refresh_progress(self, path=None):
        """Actualiza el panel con el estado actual de `.nano/agent_task.md`."""
        target = path or self.plan_path
        if not target:
            return
        plan = load_plan(Path(target))
        if plan is None:
            return
        snapshot = progress_snapshot(plan)
        self.progress_label.configure(
            text=(
                f"📊 {snapshot.completed}/{snapshot.total} pasos · "
                f"{int(snapshot.percent * 100)}% ({snapshot.active} activo)"
            )
        )
        self.progress_bar.set(snapshot.percent)
        for child in self.progress_steps.winfo_children():
            child.destroy()
        for index, step in enumerate(snapshot.steps):
            customtkinter.CTkLabel(
                self.progress_steps,
                text=step_label(step, self.current_step),
                text_color=step_color(step),
                font=("Segoe UI", 10),
                anchor="w",
            ).grid(row=0, column=index, sticky="w", padx=(0, 8))

    def _append_thinking_delta(self, delta):
        """Append streamed reasoning to the current thinking trace item."""
        if self._thinking_label is None:
            frame = customtkinter.CTkFrame(self.trace_view, fg_color="transparent")
            frame.pack(fill="x", padx=5, pady=2)
            label = customtkinter.CTkLabel(
                frame,
                text="💭 ",
                text_color=("#7030A0", "#C58AF9"),
                font=("Consolas", 11),
                anchor="w",
                justify="left",
                wraplength=280,
            )
            label.pack(fill="x")
            self._thinking_label = label
            self._thinking_text = ""

        self._thinking_text += str(delta)
        self._thinking_label.configure(text=f"💭 {self._thinking_text}")
        try:
            self.trace_view._parent_canvas.yview_moveto(1.0)
        except Exception:
            pass

    def _agent_approval_callback(self, tool_name, tool_args) -> bool:
        """Called from agent thread. Shows dialog on main thread, blocks until choice."""
        result_container = []
        event = threading.Event()
        
        def show_dialog():
            dialog = customtkinter.CTkToplevel(self)
            dialog.title("Security: Approval Required")
            dialog.geometry("450x300")
            dialog.attributes("-topmost", True)
            dialog.transient(self.winfo_toplevel())
            dialog.wait_visibility() # Ensure window is visible before grabbing focus
            dialog.grab_set() # Make modal
            
            # Content
            content_frame = customtkinter.CTkScrollableFrame(dialog, fg_color="transparent")
            content_frame.pack(fill="both", expand=True, padx=20, pady=(20, 10))
            
            title_lbl = customtkinter.CTkLabel(content_frame, text=f"⚠️ Agent request to execute:\n{tool_name}", font=("Segoe UI", 14, "bold"))
            title_lbl.pack(anchor="w", pady=(0, 10))
            
            args_str = json.dumps(tool_args, indent=2)
            args_lbl = customtkinter.CTkLabel(content_frame, text=args_str, font=("Consolas", 11), justify="left")
            args_lbl.pack(anchor="w")
            
            # Buttons
            btn_frame = customtkinter.CTkFrame(dialog, fg_color="transparent")
            btn_frame.pack(side="bottom", fill="x", padx=20, pady=20)
            
            def handle_result(approved):
                result_container.append(approved)
                dialog.destroy()
                event.set()
                
            dialog.protocol("WM_DELETE_WINDOW", lambda: handle_result(False))
                
            btn_approve = customtkinter.CTkButton(btn_frame, text="✅ Approve", fg_color="#107C10", hover_color="#0E6B0E", command=lambda: handle_result(True))
            btn_approve.pack(side="left", padx=10, expand=True)
            
            btn_deny = customtkinter.CTkButton(btn_frame, text="❌ Deny", fg_color="#D13438", hover_color="#B71C1C", command=lambda: handle_result(False))
            btn_deny.pack(side="right", padx=10, expand=True)

        self.after(0, show_dialog)
        event.wait()
        
        return result_container[0] if result_container else False

    def _reset_ui(self):
        self.is_running = False
        self.action_btn.configure(state="normal", text="🚀 Start Agent", fg_color="#107C10")
        self.goal_entry.configure(state="normal")
        self.goal_entry.delete(0, "end")

    def _add_trace_item(self, event_type, message):
        """Add a visual item to the trace view."""
        
        # Style config
        colors = {
            "thinking": ("#666666", "#999999"), # Gray
            "thinking_delta": ("#7030A0", "#C58AF9"),
            "thought":  ("#333333", "#E0E0E0"), # Normal Text
            "tool":     ("#007ACC", "#4A9EFF"), # Blue
            "answer":   ("#107C10", "#6CC45E"), # Green
            "error":    ("#D13438", "#F48771"), # Red
            "user":     ("#000000", "#FFFFFF"), # Bold
            "system":   ("#888888", "#888888"),
            "plan":     ("#7030A0", "#C58AF9"),
            "plan_updated": ("#7030A0", "#C58AF9"),
            "bug":     ("#E65100", "#FFB74D"),
            "bug_explanation": ("#6A1B9A", "#CE93D8"),
            "artifact": ("#00695C", "#80CBC4"),
            "code_review": ("#4527A0", "#B39DDB"),
            "skill_auto": ("#00695C", "#80CBC4"),
            "separator":("#CCCCCC", "#444444")
        }
        
        icon = {
            "thinking": "🤔",
            "thinking_delta": "💭",
            "thought": "💭",
            "tool": "🛠️",
            "answer": "✅",
            "error": "❌",
            "user": "👤",
            "system": "ℹ️",
            "plan": "📋",
            "plan_updated": "📝",
            "bug": "🐞",
            "bug_explanation": "💡",
            "artifact": "📄",
            "code_review": "🔍",
            "skill_auto": "🧠",
            "separator": ""
        }
        
        evt = event_type.lower()
        color = colors.get(evt, colors["thought"])
        prefix = icon.get(evt, "")
        
        if evt == "separator":
            sep = customtkinter.CTkFrame(self.trace_view, height=2, fg_color=color)
            sep.pack(fill="x", padx=10, pady=10)
            return

        # Container
        item_frame = customtkinter.CTkFrame(self.trace_view, fg_color="transparent")
        item_frame.pack(fill="x", padx=5, pady=2)
        
        if evt == "tool":
            # Special formatting for tool calls (monospaced look)
            lbl = customtkinter.CTkLabel(
                item_frame, 
                text=f"{prefix} {message}", 
                text_color=color, 
                font=("Consolas", 11),
                anchor="w", justify="left", wraplength=280
            )
            lbl.pack(fill="x")
        else:
            # Normal text
            font = ("Segoe UI", 12)
            if evt == "user" or evt == "answer":
                font = ("Segoe UI", 12, "bold")
                
            lbl = customtkinter.CTkLabel(
                item_frame,
                text=f"{prefix} {message}",
                text_color=color,
                font=font,
                anchor="w", justify="left", wraplength=280
            )
            lbl.pack(fill="x")

        # Auto-scroll
        try:
            self.trace_view._parent_canvas.yview_moveto(1.0)
        except:
            pass
