"""Debug Panel: VS Code-style Run & Debug sidebar panel.

Includes execution controls, breakpoint list, launch configuration picker,
variable inspector, watch expressions and call stack views.
"""
import os
import tkinter as tk

import customtkinter as ctk
from tkinter import TclError

from core.debugger.breakpoint_manager import BreakpointManager
from core.debugger.call_stack import CallStack
from core.debugger.frame_args import format_arguments, resolve_arguments
from core.debugger.launch_config import LaunchConfigManager
from core.debugger.variable_inspector import VariableInspector
from event_bus import Events, event_bus
from logger import logger


class DebugPanel(ctk.CTkFrame):
    """Debug/Run panel for the sidebar with execution controls and inspection."""

    SCOPE_LABELS = {"local": "Local", "global": "Global"}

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
        self._var_scope = "local"
        self._watch_values: dict = {}
        self._tooltip_window = None
        self._value_popup = None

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
        config_row = ctk.CTkFrame(self, fg_color="transparent")
        config_row.pack(fill="x", padx=10, pady=(8, 2))

        self.config_menu = ctk.CTkOptionMenu(
            config_row, values=config_names, height=28, font=("Segoe UI", 10),
            fg_color=("#E4E4E4", "#3A3A3A"), button_color=("#CCCCCC", "#4A4A4A"),
        )
        self.config_menu.pack(side="left", fill="x", expand=True)
        self.config_menu.set(config_names[0])

        self.btn_reload_configs = ctk.CTkButton(
            config_row, text="⟳", width=28, height=28, font=("Segoe UI", 13),
            fg_color="transparent", hover_color=("#D0D0D0", "#404040"),
            command=self._reload_launch_configs
        )
        self.btn_reload_configs.pack(side="right", padx=(4, 0))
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
        var_header = ctk.CTkFrame(self, fg_color="transparent")
        var_header.pack(fill="x", padx=10)

        ctk.CTkLabel(
            var_header, text="VARIABLES",
            font=("Segoe UI", 10, "bold"), text_color=("#666666", "#999999")
        ).pack(side="left")

        self.scope_menu = ctk.CTkOptionMenu(
            var_header, values=["Local", "Global"], width=80, height=20,
            font=("Segoe UI", 9), command=self._on_scope_changed,
            fg_color=("#E4E4E4", "#3A3A3A"), button_color=("#CCCCCC", "#4A4A4A"),
        )
        self.scope_menu.set(self.SCOPE_LABELS["local"])
        self.scope_menu.pack(side="right")

        self.var_scroll = ctk.CTkScrollableFrame(self, fg_color="transparent", height=120)
        self.var_scroll.pack(fill="x", padx=5, pady=5)
        self.variable_inspector.add_listener(self._on_variables_changed)
        self._refresh_variables()

        # ── Watch expressions ───────────────────────────────
        ctk.CTkLabel(
            self, text="WATCH",
            font=("Segoe UI", 10, "bold"), text_color=("#666666", "#999999")
        ).pack(fill="x", padx=10)

        watch_row = ctk.CTkFrame(self, fg_color="transparent")
        watch_row.pack(fill="x", padx=10)

        self.watch_entry = ctk.CTkEntry(
            watch_row, placeholder_text="Expresión a observar (p. ej. x + 1)",
            height=26, font=("Consolas", 10)
        )
        self.watch_entry.pack(side="left", fill="x", expand=True)
        self.watch_entry.bind("<Return>", lambda _e: self._add_watch())

        self.btn_add_watch = ctk.CTkButton(
            watch_row, text="+", width=28, height=26, font=("Segoe UI", 12),
            command=self._add_watch
        )
        self.btn_add_watch.pack(side="right", padx=(4, 0))

        self.watch_scroll = ctk.CTkScrollableFrame(self, fg_color="transparent", height=70)
        self.watch_scroll.pack(fill="x", padx=5, pady=5)

        # ── Call Stack ──────────────────────────────────────
        ctk.CTkLabel(
            self, text="CALL STACK",
            font=("Segoe UI", 10, "bold"), text_color=("#666666", "#999999")
        ).pack(fill="x", padx=10)

        self.cs_scroll = ctk.CTkScrollableFrame(self, fg_color="transparent", height=120)
        self.cs_scroll.pack(fill="x", padx=5, pady=5)
        self.call_stack.add_listener(self._on_call_stack_changed)
        self._refresh_call_stack()

        # ── Debug Console ───────────────────────────────────
        ctk.CTkLabel(
            self, text="DEBUG CONSOLE",
            font=("Segoe UI", 10, "bold"), text_color=("#666666", "#999999")
        ).pack(fill="x", padx=10)

        self.output_text = ctk.CTkTextbox(self, fg_color=("#F3F3F3", "#1E1E1E"))
        self.output_text.pack(fill="both", expand=True, padx=5, pady=5)
        self.output_text.configure(state="disabled", font=("Consolas", 10))

        # ── Manual pdb commands ─────────────────────────────
        cmd_row = ctk.CTkFrame(self, fg_color="transparent")
        cmd_row.pack(fill="x", padx=5, pady=(0, 5))

        self.cmd_entry = ctk.CTkEntry(
            cmd_row, placeholder_text="Comando pdb (p, w, bt, args, pp…)",
            height=26, font=("Consolas", 10)
        )
        self.cmd_entry.pack(side="left", fill="x", expand=True)
        self.cmd_entry.bind("<Return>", lambda _e: self._send_manual_command())

        self.btn_send_command = ctk.CTkButton(
            cmd_row, text="Send", width=52, height=26, font=("Segoe UI", 10),
            command=self._send_manual_command
        )
        self.btn_send_command.pack(side="right", padx=(4, 0))

    def destroy(self):
        """Unsubscribe from the event bus before destroying the panel."""
        try:
            event_bus.unsubscribe(Events.WORKSPACE_CHANGED, self._on_workspace_changed)
        except Exception:
            pass
        self._hide_tooltip()
        self._close_value_popup()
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

    def _reload_launch_configs(self):
        """Reload `launch.json` from disk (explicit user action)."""
        self._load_launch_config()
        self.append_output("Launch configurations reloaded.")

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

    def _get_selected_config(self):
        """Return the launch configuration selected in the picker."""
        menu = getattr(self, 'config_menu', None)
        if menu is None:
            return None
        try:
            name = menu.get()
        except Exception:
            return None
        return self.launch_manager.get_by_name(name)

    # ── Breakpoints ─────────────────────────────────────────
    def _on_breakpoint_changed(self, file_path, line, added):
        self._refresh_breakpoints()

    def connect_line_numbers(self, line_numbers):
        """Wire breakpoint manager to the editor's line numbers widget."""
        line_numbers.set_breakpoint_manager(self.bp_manager, None)

    def _workspace_root(self):
        """First folder of the active workspace, or None."""
        try:
            folders = self.app.workspace_manager.get_folders()
            return folders[0] if folders else None
        except Exception:
            return None

    def _display_path(self, file_path):
        """Path relative to the workspace root (absolute when outside it)."""
        root = self._workspace_root()
        if root:
            try:
                relative = os.path.relpath(file_path, root)
                if not relative.startswith(".."):
                    return relative
            except (ValueError, TypeError):
                pass
        return file_path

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
            display = self._display_path(fp)
            for ln in lines:
                row = ctk.CTkFrame(self.bp_scroll, fg_color="transparent", height=24)
                row.pack(fill="x", pady=1)
                ctk.CTkLabel(
                    row, text="●", text_color="#E5144B", font=("Segoe UI", 12), width=16
                ).pack(side="left", padx=2)
                label = ctk.CTkLabel(
                    row, text=f"{display}:{ln}", anchor="w",
                    font=("Segoe UI", 11), text_color=("#333333", "#CCCCCC")
                )
                label.pack(side="left", fill="x", expand=True)
                # La ruta completa evita confundir ficheros con el mismo nombre.
                self._attach_tooltip(label, fp)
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

    # ── Tooltips ────────────────────────────────────────────
    def _attach_tooltip(self, widget, text):
        """Show ``text`` in a floating tooltip while the pointer is over ``widget``."""
        # Se guarda el texto en el widget para poder consultarlo sin abrir el tooltip.
        widget._nano_tooltip = text
        widget.bind("<Enter>", lambda _e: self._show_tooltip(widget, text))
        widget.bind("<Leave>", lambda _e: self._hide_tooltip())

    def _show_tooltip(self, widget, text):
        self._hide_tooltip()
        try:
            tip = tk.Toplevel(widget)
            tip.overrideredirect(True)
            tip.attributes("-topmost", True)
            x = widget.winfo_rootx() + 12
            y = widget.winfo_rooty() + widget.winfo_height() + 4
            tip.geometry(f"+{x}+{y}")
            ctk.CTkLabel(
                tip, text=text, font=("Segoe UI", 9), justify="left", wraplength=420,
                fg_color=("#FFFFE0", "#2D2D2D"), text_color=("#000000", "#EEEEEE"),
                corner_radius=4,
            ).pack(padx=6, pady=3)
            self._tooltip_window = tip
        except Exception as e:
            logger.error(f"Failed to show tooltip: {e}")

    def _hide_tooltip(self):
        window = getattr(self, "_tooltip_window", None)
        self._tooltip_window = None
        if window is not None:
            try:
                window.destroy()
            except Exception:
                pass

    # ── Variables ───────────────────────────────────────────
    def _on_variables_changed(self, scope):
        self._refresh_variables()

    def set_variables_text(self, text, scope: str = "local"):
        """Parse pdb ``locals()``/``globals()`` output and refresh the view."""
        self.variable_inspector.parse_and_set(text, scope)

    def _on_scope_changed(self, value):
        """Switch between the locals and the globals of the paused frame."""
        scope = "global" if value == "Global" else "local"
        self._var_scope = scope
        self._refresh_variables()
        if scope == "global" and not self.variable_inspector.get_variables("global"):
            self._request_scope(scope)

    def _request_scope(self, scope):
        """Ask the debugger for the variables of a scope."""
        if self.exec_controller:
            self.exec_controller.request_variables(scope)

    def _refresh_variables(self):
        for w in self.var_scroll.winfo_children():
            w.destroy()

        variables = self.variable_inspector.get_variables(self._var_scope)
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
            value_label = ctk.CTkLabel(
                row, text=var.value, anchor="w", justify="left", wraplength=180,
                font=("Consolas", 10), text_color=("#0451A5", "#9CDCFE"),
                cursor="hand2"
            )
            value_label.pack(side="left", fill="x", expand=True)
            # Doble clic: valor completo en un popup (T-006).
            value_label.bind("<Double-Button-1>", lambda _e, v=var: self._show_value_popup(v))
            self._attach_tooltip(value_label, f"{var.name} = {var.value}")

    def _show_value_popup(self, variable):
        """Show the full value of a variable in a scrollable popup."""
        self._close_value_popup()
        try:
            window = ctk.CTkToplevel(self)
            window.title(f"Valor de {variable.name}")
            window.geometry("520x320")
            box = ctk.CTkTextbox(window, wrap="word", font=("Consolas", 10))
            box.pack(fill="both", expand=True, padx=8, pady=8)
            box.insert("1.0", variable.value)
            box.configure(state="disabled")
            self._value_popup = window
        except Exception as e:
            logger.error(f"Failed to show value popup: {e}")

    def _close_value_popup(self):
        window = getattr(self, "_value_popup", None)
        self._value_popup = None
        if window is not None:
            try:
                window.destroy()
            except Exception:
                pass

    # ── Watch expressions ───────────────────────────────────
    def _add_watch(self):
        """Add the expression of the input to the watch list and evaluate it."""
        expression = self.watch_entry.get().strip()
        if not expression:
            return
        self._watch_values.setdefault(expression, "")
        try:
            self.watch_entry.delete(0, "end")
        except Exception:
            pass
        self._refresh_watch()
        if self.exec_controller:
            self.exec_controller.request_expression(expression)

    def set_watch_result(self, expression: str, value: str):
        """Store the value evaluated for a watch expression."""
        self._watch_values[expression] = value.strip()
        self._refresh_watch()

    def _refresh_watch(self):
        for w in self.watch_scroll.winfo_children():
            w.destroy()

        if not self._watch_values:
            ctk.CTkLabel(
                self.watch_scroll, text="Sin expresiones.",
                text_color=("#666666", "#999999"), font=("Segoe UI", 11)
            ).pack(pady=10)
            return

        for expression, value in self._watch_values.items():
            row = ctk.CTkFrame(self.watch_scroll, fg_color="transparent", height=22)
            row.pack(fill="x", pady=1)
            ctk.CTkLabel(
                row, text=expression, width=110, anchor="w",
                font=("Consolas", 10), text_color=("#333333", "#CCCCCC")
            ).pack(side="left", padx=2)
            ctk.CTkLabel(
                row, text=value or "…", anchor="w", justify="left", wraplength=180,
                font=("Consolas", 10), text_color=("#0451A5", "#9CDCFE")
            ).pack(side="left", fill="x", expand=True)

    # ── Call Stack ──────────────────────────────────────────
    def _on_call_stack_changed(self, frames):
        self._refresh_call_stack()

    def set_call_stack_text(self, text):
        """Parse pdb ``where`` output and refresh the call stack view."""
        frames = CallStack.parse_where(text)
        self.call_stack.set_frames(frames)

    def _frame_arguments(self, frame):
        """Arguments of a frame: parsed from pdb or inferred from the source."""
        if frame.arguments:
            return frame.arguments
        if not frame.is_current:
            return ""
        locals_map = {v.name: v.value for v in self.variable_inspector.get_variables("local")}
        return format_arguments(resolve_arguments(frame.file_path, frame.line, locals_map))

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
            arguments = self._frame_arguments(frame)
            text = f"{prefix}{filename}:{frame.line}  {frame.function}({arguments})"
            label = ctk.CTkLabel(
                self.cs_scroll,
                text=text,
                anchor="w",
                font=("Consolas", 10, "bold") if frame.is_current else ("Consolas", 10),
                text_color=("#0451A5", "#4EC9B0") if frame.is_current else ("#333333", "#CCCCCC"),
                cursor="hand2"
            )
            label.pack(fill="x", pady=1, padx=2)
            label.bind("<Button-1>", lambda _e, f=frame: self._goto_frame(f))
            self._attach_tooltip(label, f"{frame.file_path}:{frame.line}")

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

    def _resolve_config_value(self, value):
        """Resolve ``${file}`` and ``${workspaceFolder}`` in a launch config value.

        No usar el nombre ``_substitute``: ``tkinter.Misc._substitute`` es el
        conversor interno de eventos usado por ``bind()`` y sería sobrescrito.
        """
        if not value:
            return value
        if value == "${file}":
            return self._get_active_file() or value
        if value == "${workspaceFolder}":
            return self._workspace_root() or value
        return value

    def _get_selected_program(self):
        """Resolve the program path from the selected launch configuration."""
        config = self._get_selected_config()
        if config and config.program and config.program not in ("${file}", ""):
            program = self._resolve_config_value(config.program)
            if not os.path.isabs(program):
                root = self._workspace_root()
                candidate = os.path.join(root, program) if root else program
                if os.path.isfile(candidate):
                    return candidate
            return program
        return self._get_active_file()

    def _selected_args(self):
        """Resolve the arguments of the selected launch configuration."""
        config = self._get_selected_config()
        if not config:
            return []
        return [self._resolve_config_value(arg) for arg in config.args]

    def _selected_cwd(self):
        """Resolve the working directory of the selected launch configuration."""
        config = self._get_selected_config()
        if not config:
            return None
        return self._resolve_config_value(config.cwd)

    def _run_file(self):
        """Run the program of the selected launch configuration."""
        program = self._get_selected_program()
        if not program:
            feedback = getattr(self.app, 'feedback', None)
            if feedback:
                feedback.show_warning("No file to run")
            return

        runner = getattr(self.app, 'run_program', None)
        if callable(runner):
            runner(program, args=self._selected_args(), cwd=self._selected_cwd())
        elif hasattr(self.app, 'run_current_file'):
            self.app.run_current_file()

    def _debug_file(self):
        """Start a debug session with the current breakpoints."""
        if not self.exec_controller:
            logger.warning("No execution controller configured")
            return

        file_path = self._get_selected_program()
        if not file_path:
            feedback = getattr(self.app, 'feedback', None)
            if feedback:
                feedback.show_warning("No file to debug")
            return

        self.clear_inspection()
        self._set_debug_buttons(True)
        self.exec_controller.start_debug(file_path, self.bp_manager.get_all_breakpoints())

    def request_debug_data(self):
        """Ask the debugger for the data shown in the panel."""
        if not self.exec_controller:
            return
        self.exec_controller.request_call_stack()
        self.exec_controller.request_variables("local")
        if self._var_scope == "global" or self.variable_inspector.get_variables("global"):
            self.exec_controller.request_variables("global")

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

    def _send_manual_command(self):
        """Send a command typed by the user to the pdb session."""
        command = self.cmd_entry.get().strip()
        if not command:
            return
        if self.exec_controller:
            self.exec_controller.send_command(command)
        try:
            self.cmd_entry.delete(0, "end")
        except Exception:
            pass
        self.append_output(f"(Pdb) {command}")

    def append_output(self, text: str):
        """Append safe text to the debug console."""
        self.output_text.configure(state="normal")
        self.output_text.insert("end", text + "\n")
        self.output_text.see("end")
        self.output_text.configure(state="disabled")
