"""Debug Panel: VS Code-style Run & Debug sidebar panel.

Includes execution controls, breakpoint list, launch configuration picker,
variable inspector and call stack views.
"""
import customtkinter as ctk
from tkinter import TclError

from core.debugger.breakpoint_manager import BreakpointManager
from core.debugger.variable_inspector import VariableInspector
from core.debugger.call_stack import CallStack
from core.debugger.launch_config import LaunchConfigManager
from event_bus import event_bus, Events
from logger import logger


class DebugPanel(ctk.CTkFrame):
    """Debug/Run panel for the sidebar with execution controls and inspection."""

    def __init__(self, master, app):
        super().__init__(master, fg_color=("#F3F3F3", "#252526"), corner_radius=0)
        self.app = app

        # Shared models
        self.bp_manager = BreakpointManager()
        self.variable_inspector = VariableInspector()
        self.call_stack = CallStack()
        self.launch_manager = LaunchConfigManager()
        self.exec_controller = None
        self._current_line = None

        self._load_launch_config()
        # Recargar `launch.json` cuando cambia el workspace.
        event_bus.subscribe(Events.WORKSPACE_CHANGED, self._on_workspace_changed)

        # ── Header ──────────────────────────────────────────
        header = ctk.CTkFrame(self, height=35, fg_color=("#E8E8E8", "#2D2D2D"), corner_radius=0)
        header.pack(fill="x")
        header.pack_propagate(False)

        ctk.CTkLabel(
            header, text="RUN AND DEBUG",
            font=("Segoe UI", 11, "bold"),
            text_color=("#383838", "#CCCCCC")
        ).pack(side="left", padx=10, pady=8)

        # ── Launch configuration picker ─────────────────────
        config_names = [c.name for c in self.launch_manager.get_configurations()] or ["No configurations"]
        self.config_menu = ctk.CTkOptionMenu(
            self, values=config_names, height=28, font=("Segoe UI", 10),
            fg_color=("#E4E4E4", "#3A3A3A"), button_color=("#CCCCCC", "#4A4A4A"),
        )
        self.config_menu.set(config_names[0])
        self.config_menu.pack(fill="x", padx=10, pady=(8, 2))
        self._refresh_config_menu()

        # ── Run Controls ────────────────────────────────────
        controls = ctk.CTkFrame(self, fg_color="transparent")
        controls.pack(fill="x", padx=10, pady=5)

        ctk.CTkButton(
            controls, text="▶ Run Current File",
            command=self._run_file,
            height=32, font=("Segoe UI", 11),
            fg_color=("#007ACC", "#007ACC")
        ).pack(fill="x", pady=(0, 5))

        ctk.CTkButton(
            controls, text="🐛 Debug Current File",
            command=self._debug_file,
            height=32, font=("Segoe UI", 11),
            fg_color=("#6A0DAD", "#6A0DAD"),
            hover_color=("#8B2FC9", "#8B2FC9")
        ).pack(fill="x", pady=(0, 5))

        # ── Step Controls ───────────────────────────────────
        step_frame = ctk.CTkFrame(self, fg_color="transparent")
        step_frame.pack(fill="x", padx=10, pady=5)

        self.btn_continue = ctk.CTkButton(
            step_frame, text="▶ Continue", width=75, height=26,
            command=self._debug_continue, font=("Segoe UI", 10), state="disabled"
        )
        self.btn_continue.pack(side="left", padx=2)

        self.btn_step_over = ctk.CTkButton(
            step_frame, text="⤵ Over", width=55, height=26,
            command=self._debug_step_over, font=("Segoe UI", 10), state="disabled"
        )
        self.btn_step_over.pack(side="left", padx=2)

        self.btn_step_into = ctk.CTkButton(
            step_frame, text="↓ Into", width=50, height=26,
            command=self._debug_step_into, font=("Segoe UI", 10), state="disabled"
        )
        self.btn_step_into.pack(side="left", padx=2)

        self.btn_stop = ctk.CTkButton(
            step_frame, text="■ Stop", width=60, height=26,
            command=self._debug_stop, font=("Segoe UI", 10),
            fg_color="#B00020", hover_color="#CF6679", state="disabled"
        )
        self.btn_stop.pack(side="left", padx=2)

        # ── Divider ─────────────────────────────────────────
        ctk.CTkFrame(self, height=1, fg_color=("#D0D0D0", "#3E3E42")).pack(fill="x", pady=5)

        # ── Breakpoints ─────────────────────────────────────
        bp_header = ctk.CTkFrame(self, fg_color="transparent")
        bp_header.pack(fill="x", padx=10)

        ctk.CTkLabel(
            bp_header, text="BREAKPOINTS",
            font=("Segoe UI", 10, "bold"), text_color=("#666666", "#999999")
        ).pack(side="left")

        ctk.CTkButton(
            bp_header, text="Clear All", width=60, height=20,
            font=("Segoe UI", 9), fg_color="transparent",
            hover_color=("#D0D0D0", "#404040"),
            command=self._clear_all_breakpoints
        ).pack(side="right")

        self.bp_scroll = ctk.CTkScrollableFrame(self, fg_color="transparent", height=110)
        self.bp_scroll.pack(fill="x", padx=5, pady=5)
        self.bp_manager.add_listener(self._on_breakpoint_changed)
        self._refresh_breakpoints()

        # ── Variables ───────────────────────────────────────
        ctk.CTkLabel(
            self, text="VARIABLES", font=("Segoe UI", 10, "bold"),
            text_color=("#666666", "#999999")
        ).pack(fill="x", padx=10)

        self.var_scroll = ctk.CTkScrollableFrame(self, fg_color="transparent", height=120)
        self.var_scroll.pack(fill="x", padx=5, pady=5)
        self.variable_inspector.add_listener(self._on_variables_changed)
        self._refresh_variables()

        # ── Call Stack ──────────────────────────────────────
        ctk.CTkLabel(
            self, text="CALL STACK", font=("Segoe UI", 10, "bold"),
            text_color=("#666666", "#999999")
        ).pack(fill="x", padx=10)

        self.cs_scroll = ctk.CTkScrollableFrame(self, fg_color="transparent", height=120)
        self.cs_scroll.pack(fill="x", padx=5, pady=5)
        self.call_stack.add_listener(self._on_call_stack_changed)
        self._refresh_call_stack()

        # ── Debug Console ───────────────────────────────────
        ctk.CTkLabel(
            self, text="DEBUG CONSOLE", font=("Segoe UI", 10, "bold"),
            text_color=("#666666", "#999999")
        ).pack(fill="x", padx=10)

        self.output_text = ctk.CTkTextbox(self, fg_color=("#F3F3F3", "#1E1E1E"))
        self.output_text.pack(fill="both", expand=True, padx=5, pady=5)
        self.output_text.configure(state="disabled", font=("Consolas", 10))

    def destroy(self):
        """Unsubscribe from the event bus before destroying the panel."""
        try:
            event_bus.unsubscribe(Events.WORKSPACE_CHANGED, self._on_workspace_changed)
        except Exception:
            pass
        super().destroy()

    # ── Configuration ───────────────────────────────────────
    def _load_launch_config(self):
        """Load ``.nano/launch.json`` from the active workspace if available."""
        try:
            if hasattr(self.app, 'workspace_manager'):
                folders = self.app.workspace_manager.get_folders()
                if folders:
                    self.launch_manager.load_from_workspace(folders[0])
        except Exception as e:
            logger.error(f"Failed to load launch configuration: {e}")
        self._refresh_config_menu()

    def _on_workspace_changed(self, folders):
        """Workspace changed: reload the launch configurations."""
        self._load_launch_config()

    def _refresh_config_menu(self):
        """Refresh the configuration picker with the currently loaded configs."""
        menu = getattr(self, 'config_menu', None)
        if menu is None:
            return
        configs = self.launch_manager.get_configurations()
        names = [c.name for c in configs] or ["No configurations"]
        try:
            menu.configure(values=names)
            current = menu.get()
            menu.set(current if current in names else names[0])
        except Exception as e:
            logger.error(f"Failed to refresh configuration picker: {e}")

    # ── Breakpoints ─────────────────────────────────────────
    def _on_breakpoint_changed(self, file_path, line, added):
        self._refresh_breakpoints()

    def connect_line_numbers(self, line_numbers):
        """Wire breakpoint manager to the editor's line numbers widget."""
        line_numbers.set_breakpoint_manager(self.bp_manager, None)

    def _refresh_breakpoints(self):
        for w in self.bp_scroll.winfo_children():
            w.destroy()

        all_bps = self.bp_manager.get_all_breakpoints()
        if not all_bps:
            ctk.CTkLabel(
                self.bp_scroll, text="No breakpoints set.",
                text_color=("#666666", "#999999"), font=("Segoe UI", 11)
            ).pack(pady=20)
            return

        for fp, lines in all_bps.items():
            filename = fp.split('/')[-1]
            for ln in lines:
                row = ctk.CTkFrame(self.bp_scroll, fg_color="transparent", height=24)
                row.pack(fill="x", pady=1)
                ctk.CTkLabel(
                    row, text="●", text_color="#E5144B", font=("Segoe UI", 12), width=16
                ).pack(side="left", padx=2)
                ctk.CTkLabel(
                    row, text=f"{filename}:{ln}", anchor="w",
                    font=("Segoe UI", 11), text_color=("#333333", "#CCCCCC")
                ).pack(side="left", fill="x", expand=True)
                ctk.CTkButton(
                    row, text="✕", width=22, height=22, font=("Segoe UI", 9),
                    fg_color="transparent", text_color=("#666666", "#999999"),
                    hover_color=("#D0D0D0", "#404040"),
                    command=lambda f=fp, l=ln: self._remove_bp(f, l)
                ).pack(side="right", padx=2)

    def _remove_bp(self, fp, ln):
        self.bp_manager.remove_breakpoint(fp, ln)
        self._redraw_line_numbers()

    def _clear_all_breakpoints(self):
        self.bp_manager.clear_all()
        self._redraw_line_numbers()

    def _redraw_line_numbers(self):
        tm = getattr(self.app, 'tab_manager', None)
        if tm is not None and getattr(tm, 'line_numbers', None):
            tm.line_numbers.redraw()

    # ── Variables ───────────────────────────────────────────
    def _on_variables_changed(self, scope):
        self._refresh_variables()

    def set_variables_text(self, text):
        """Parse pdb ``locals()`` output and refresh the variables view."""
        self.variable_inspector.parse_and_set(text, "local")

    def _refresh_variables(self):
        for w in self.var_scroll.winfo_children():
            w.destroy()

        variables = self.variable_inspector.get_variables()
        if not variables:
            ctk.CTkLabel(
                self.var_scroll, text="Not debugging.",
                text_color=("#666666", "#999999"), font=("Segoe UI", 11)
            ).pack(pady=20)
            return

        for var in variables:
            row = ctk.CTkFrame(self.var_scroll, fg_color="transparent", height=24)
            row.pack(fill="x", pady=1)
            ctk.CTkLabel(
                row, text=var.name, width=80, anchor="w",
                font=("Consolas", 10), text_color=("#333333", "#CCCCCC")
            ).pack(side="left", padx=2)
            ctk.CTkLabel(
                row, text=var.value, anchor="w", justify="left", wraplength=180,
                font=("Consolas", 10), text_color=("#0451A5", "#9CDCFE")
            ).pack(side="left", fill="x", expand=True)

    # ── Call Stack ──────────────────────────────────────────
    def _on_call_stack_changed(self, frames):
        self._refresh_call_stack()

    def set_call_stack_text(self, text):
        """Parse pdb ``where`` output and refresh the call stack view."""
        frames = CallStack.parse_where(text)
        self.call_stack.set_frames(frames)

    def _refresh_call_stack(self):
        for w in self.cs_scroll.winfo_children():
            w.destroy()

        frames = self.call_stack.frames
        if not frames:
            ctk.CTkLabel(
                self.cs_scroll, text="Not debugging.",
                text_color=("#666666", "#999999"), font=("Segoe UI", 11)
            ).pack(pady=20)
            return

        for frame in frames:
            filename = frame.file_path.split('/')[-1]
            prefix = "▶ " if frame.is_current else "  "
            label = ctk.CTkLabel(
                self.cs_scroll,
                text=f"{prefix}{filename}:{frame.line}  {frame.function}",
                anchor="w",
                font=("Consolas", 10, "bold") if frame.is_current else ("Consolas", 10),
                text_color=("#0451A5", "#4EC9B0") if frame.is_current else ("#333333", "#CCCCCC"),
                cursor="hand2"
            )
            label.pack(fill="x", pady=1, padx=2)
            label.bind("<Button-1>", lambda _e, f=frame: self._goto_frame(f))

    def _goto_frame(self, frame):
        """Navigate the editor to a call stack frame."""
        try:
            if hasattr(self.app, 'open_file_at_line'):
                self.app.open_file_at_line(frame.file_path, frame.line)
        except Exception as e:
            logger.error(f"Failed to open frame: {e}")

    # ── Execution ───────────────────────────────────────────
    def _get_active_file(self):
        tab = self.app.tab_manager.get_current_tab()
        return tab.file_path if tab else None

    def _get_selected_program(self):
        """Resolve the program path from the selected launch configuration."""
        cfg = self.launch_manager.get_by_name(self.config_menu.get())
        if cfg and cfg.program and cfg.program not in ("${file}", ""):
            return cfg.program
        return self._get_active_file()

    def _run_file(self):
        """Delegate to app's run_current_file."""
        if hasattr(self.app, 'run_current_file'):
            self.app.run_current_file()

    def _debug_file(self):
        """Start a debug session with the current breakpoints."""
        if not self.exec_controller:
            logger.warning("No execution controller configured")
            return

        file_path = self._get_selected_program()
        if not file_path:
            if hasattr(self.app, 'feedback'):
                self.app.feedback.show_warning("No file to debug")
            return

        self.clear_inspection()
        self._set_debug_buttons(True)
        self.exec_controller.start_debug(file_path, self.bp_manager.get_all_breakpoints())

    def clear_inspection(self):
        """Clear variables and call stack views."""
        self.variable_inspector.clear()
        self.call_stack.clear()
        self._clear_current_line_highlight()

    def _clear_current_line_highlight(self):
        """Remove the debug highlight tag from the editor."""
        try:
            text_area = self.app.tab_manager.text_area
            text_area.tag_remove("debug_current", "1.0", "end")
        except (TclError, AttributeError):
            pass

    def highlight_current_line(self, line):
        """Highlight the currently paused line in the editor."""
        self._current_line = line
        try:
            text_area = self.app.tab_manager.text_area
        except AttributeError:
            return
        if not line:
            return
        try:
            text_area.tag_remove("debug_current", "1.0", "end")
            text_area.tag_config("debug_current", background="#825502")
            text_area.tag_add("debug_current", f"{line}.0", f"{line}.end")
            text_area.see(f"{line}.0")
        except (TclError, AttributeError):
            pass

    def _debug_continue(self):
        if self.exec_controller:
            self.exec_controller.send_command("c")

    def _debug_step_over(self):
        if self.exec_controller:
            self.exec_controller.send_command("n")

    def _debug_step_into(self):
        if self.exec_controller:
            self.exec_controller.send_command("s")

    def _debug_stop(self):
        if self.exec_controller:
            self.exec_controller.stop()
        self._set_debug_buttons(False)
        self.clear_inspection()

    def _set_debug_buttons(self, active: bool):
        """Enable/disable debug step controls."""
        state = "normal" if active else "disabled"
        self.btn_continue.configure(state=state)
        self.btn_step_over.configure(state=state)
        self.btn_step_into.configure(state=state)
        self.btn_stop.configure(state=state)

    def append_output(self, text: str):
        """Append safe text to the debug console."""
        self.output_text.configure(state="normal")
        self.output_text.insert("end", text + "\n")
        self.output_text.see("end")
        self.output_text.configure(state="disabled")
