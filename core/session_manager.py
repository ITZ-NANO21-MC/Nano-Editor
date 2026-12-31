"""Session Manager: Save and restore editor state across restarts."""
import json
import os
from pathlib import Path
from logger import logger

# T-127: backend/modelo guardados por función de IA.
_AI_ROLE_KEYS = {
    "agent": ("AGENT_BACKEND", "AGENT_MODEL"),
    "assistant": ("ASSISTANT_BACKEND", "ASSISTANT_MODEL"),
    "terminal": ("TERMINAL_BACKEND", "TERMINAL_MODEL"),
    "autocomplete": ("AUTOCOMPLETE_BACKEND", "AUTOCOMPLETE_MODEL"),
    "snippet": ("SNIPPET_BACKEND", "SNIPPET_MODEL"),
}


class SessionManager:
    """Manages saving and restoring the editor session state."""
    
    SESSION_FILE = ".nano/session.json"
    WORKSPACE_FILE = ".nano/workspace.json"
    GLOBAL_DIR = Path.home() / ".nano-editor"
    LAST_WORKSPACE_FILE = GLOBAL_DIR / "last_workspace.json"

    def __init__(self, app):
        self.app = app
        self.GLOBAL_DIR.mkdir(parents=True, exist_ok=True)

    def _project_root(self) -> Path:
        """Raíz del proyecto: el primer folder del workspace.

        Si el propio directorio ``.nano`` se abrió como workspace, se usa su
        padre para no generar un ``.nano/.nano/session.json`` huérfano.
        """
        manager = getattr(self.app, "workspace_manager", None)
        if manager is not None and manager.folders:
            base = Path(manager.folders[0]).expanduser().resolve()
            if base.name == ".nano":
                base = base.parent
            return base
        return self.GLOBAL_DIR

    def project_root(self) -> Path:
        """Raíz del proyecto ya normalizada (expuesta a otros componentes)."""
        return self._project_root()

    @property
    def session_path(self) -> Path:
        """Único archivo de sesión del proyecto."""
        return self._project_root() / self.SESSION_FILE

    @property
    def workspace_path(self) -> Path:
        """Archivo workspace junto al session.json, en la raíz del proyecto."""
        return self._project_root() / self.WORKSPACE_FILE

    def restore_workspace(self) -> None:
        """Aplicar el último workspace antes de construir los paneles."""
        manager = getattr(self.app, "workspace_manager", None)
        if manager is None:
            return
        last_ws = self._get_last_workspace()
        if not last_ws:
            return  # sin workspace: no caer en el directorio de la aplicación
        current = list(getattr(manager, "folders", []))
        same = (
            bool(current)
            and os.path.normcase(os.path.abspath(current[0]))
            == os.path.normcase(os.path.abspath(last_ws))
        )
        if not same:
            manager.clear()
            manager.add_folder(last_ws)
        # Una raíz no escribible no debe impedir el arranque del editor.
        try:
            marker = self.workspace_path
            if marker.exists():
                manager.load_workspace(str(marker))
        except OSError as e:
            logger.error(f"Failed to load workspace marker: {e}")

    def _save_workspace_marker(self) -> None:
        """Guardar la definición del workspace junto al session.json."""
        manager = getattr(self.app, "workspace_manager", None)
        if manager is None or not manager.folders:
            return
        try:
            path = self.workspace_path
            path.parent.mkdir(parents=True, exist_ok=True)
            manager.save_workspace(str(path))
        except OSError as e:
            logger.error(f"Failed to save workspace marker: {e}")

    def _save_last_workspace(self):
        """Save the current workspace path globally so we can restore it on next launch."""
        try:
            workspace = None
            manager = getattr(self.app, "workspace_manager", None)
            if manager is not None and manager.folders:
                workspace = str(self._project_root())
            
            with open(self.LAST_WORKSPACE_FILE, 'w', encoding='utf-8') as f:
                json.dump({"last_workspace": workspace}, f)
        except Exception as e:
            logger.error(f"Failed to save last workspace: {e}")

    def _get_last_workspace(self) -> str:
        """Read the last workspace path from global config."""
        try:
            if self.LAST_WORKSPACE_FILE.exists():
                with open(self.LAST_WORKSPACE_FILE, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                ws = data.get("last_workspace")
                if ws and os.path.isdir(ws):
                    return ws
        except Exception:
            pass
        return None

    def save_session(self):
        """Save complete editor session to JSON."""
        try:
            session = {
                "open_files": self._collect_open_files(),
                "ui": self._collect_ui_state()
            }
            
            path = self.session_path
            path.parent.mkdir(parents=True, exist_ok=True)
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(session, f, indent=2, ensure_ascii=False)
            
            self._save_last_workspace()
            self._save_workspace_marker()
            logger.info(f"Session saved to {self.session_path}")
        except Exception as e:
            logger.error(f"Failed to save session: {e}")

    def restore_session(self, initial=False):
        """Restore editor session from JSON.
        
        Args:
            initial: If True, check last_workspace.json to restore the 
                     previous workspace first (used only on startup).
        """
        # On startup, reapply the last workspace (idempotent if already set)
        if initial:
            self.restore_workspace()

        path = self.session_path
        if not path.exists():
            logger.info("No session file found, starting fresh.")
            return
        
        try:
            with open(path, 'r', encoding='utf-8') as f:
                session = json.load(f)
            
            self._restore_ui_state(session.get("ui", {}))
            self._restore_open_files(session.get("open_files", []))
            
            logger.info(f"Session restored from {path}")
        except Exception as e:
            logger.error(f"Failed to restore session: {e}")

    def _collect_open_files(self) -> list:
        """Collect info about all open tabs."""
        files = []
        if not hasattr(self.app, 'tab_manager'):
            return files
            
        tab_mgr = self.app.tab_manager
        current_idx = tab_mgr.current_tab_index
        
        for i, tab in enumerate(tab_mgr.tabs):
            if tab.file_path and os.path.isfile(tab.file_path):
                # Try to get live cursor position from editor
                cursor = tab.cursor_position
                scroll = tab.scroll_position
                
                if hasattr(tab_mgr, 'editor') and i == current_idx:
                    try:
                        cursor = tab_mgr.editor.index("insert")
                        scroll = tab_mgr.editor.yview()[0]
                    except Exception:
                        pass
                
                files.append({
                    "path": tab.file_path,
                    "cursor": str(cursor),
                    "scroll": float(scroll),
                    "active": i == current_idx
                })
        return files

    def _collect_ui_state(self) -> dict:
        """Collect UI configuration state."""
        ui = {}
        
        if hasattr(self.app, 'settings_panel'):
            sp = self.app.settings_panel
            ui["font_size"] = sp.font_size_var.get()
            ui["font_family"] = sp.font_family_var.get()
            ui["syntax_theme"] = sp.style_var.get()
            ui["show_terminal"] = sp.show_terminal_var.get()
            ui["show_ai"] = sp.show_ai_var.get()
            ui["provider"] = sp.provider_var.get()
            ui["model"] = sp.ai_model_var.get()
        
        ui["ai"] = self._collect_ai_state()

        try:
            import customtkinter as ctk
            ui["appearance_mode"] = ctk.get_appearance_mode()
        except Exception as e:
            logger.error(f"Failed to read appearance mode: {e}")

        if hasattr(self.app, 'sidebar') and hasattr(self.app.sidebar, 'current_view'):
            ui["sidebar_view"] = self.app.sidebar.current_view
        
        # Window geometry
        try:
            ui["window_geometry"] = self.app.geometry()
        except Exception:
            pass
        
        return ui

    def _collect_ai_state(self) -> dict:
        """Backend y modelo globales y por función (T-127)."""
        from config import config

        roles = {}
        for role, (backend_key, model_key) in _AI_ROLE_KEYS.items():
            backend = str(config.get(backend_key, "") or "")
            model = str(config.get(model_key, "") or "")
            if backend or model:
                roles[role] = {"backend": backend, "model": model}
        return {
            "backend": str(config.get("AI_BACKEND", "litellm") or "litellm"),
            "model": str(config.get("AI_MODEL", "gemini/gemini-2.0-flash") or ""),
            "opencode_model": str(config.get("OPENCODE_MODEL", "") or ""),
            "roles": roles,
        }

    def _restore_ai_state(self, ai: dict) -> None:
        """Aplicar a `config` los backends/modelos guardados en la sesión."""
        if not isinstance(ai, dict):
            return
        from config import config

        roles = ai.get("roles") or {}
        for role, data in roles.items():
            keys = _AI_ROLE_KEYS.get(str(role))
            if not keys or not isinstance(data, dict):
                continue
            if data.get("backend"):
                config.set(keys[0], data["backend"])
            if data.get("model"):
                config.set(keys[1], data["model"])
        for key, value in (
            ("AI_BACKEND", ai.get("backend")),
            ("AI_MODEL", ai.get("model")),
            ("OPENCODE_MODEL", ai.get("opencode_model")),
        ):
            if value:
                config.set(key, value)

        from event_bus import Events, event_bus

        event_bus.emit(Events.AI_BACKEND_CHANGED, config.get("AI_BACKEND", "litellm"))

    def _restore_ui_state(self, ui: dict):
        """Restore UI configuration from session data."""
        if not ui:
            return

        # La configuración de IA se restaura aunque no haya panel de ajustes.
        self._restore_ai_state(ui.get("ai", {}))

        appearance_mode = ui.get("appearance_mode")
        if appearance_mode:
            mode = str(appearance_mode).capitalize()
            if mode in {"Light", "Dark", "System"}:
                try:
                    import customtkinter as ctk
                    ctk.set_appearance_mode(mode)
                except Exception as e:
                    logger.error(f"Failed to restore appearance mode: {e}")

        if hasattr(self.app, 'settings_panel'):
            sp = self.app.settings_panel
            
            family_var = getattr(sp, "font_family_var", None)
            family = ui.get("font_family", family_var.get() if family_var else "monospace")
            if family_var and "font_family" in ui:
                family_var.set(family)
            if "font_size" in ui:
                sp.font_size_var.set(ui["font_size"])
                self.app.update_font_size(ui["font_size"], family)
            elif "font_family" in ui:
                self.app.update_font_size(sp.font_size_var.get(), family)

            if "syntax_theme" in ui:
                sp.style_var.set(ui["syntax_theme"])
                self.app.set_syntax_theme(ui["syntax_theme"])
            
            if "show_terminal" in ui:
                sp.show_terminal_var.set(ui["show_terminal"])
            
            if "show_ai" in ui:
                sp.show_ai_var.set(ui["show_ai"])
            
            # Apply panel visibility
            sp.update_panels()
        
        if "sidebar_view" in ui and hasattr(self.app, 'sidebar'):
            self.app.sidebar.switch_view(ui["sidebar_view"])
        
        if "window_geometry" in ui:
            try:
                self.app.geometry(ui["window_geometry"])
            except Exception:
                pass

    def _restore_open_files(self, files: list):
        """Restore previously open files."""
        if not files or not hasattr(self.app, 'open_file'):
            return
        
        active_path = None
        
        for file_info in files:
            path = file_info.get("path", "")
            if not path or not os.path.isfile(path):
                logger.warning(f"Session: skipping missing file {path}")
                continue
            
            try:
                self.app.open_file(path)
                
                # Restore cursor and scroll position
                cursor = file_info.get("cursor", "1.0")
                scroll = file_info.get("scroll", 0.0)
                
                if hasattr(self.app, 'tab_manager'):
                    tab = self.app.tab_manager.get_current_tab()
                    if tab:
                        tab.cursor_position = cursor
                        tab.scroll_position = scroll
                    
                    # Apply cursor/scroll to the live editor
                    if hasattr(self.app.tab_manager, 'editor') and self.app.tab_manager.editor:
                        editor = self.app.tab_manager.editor
                        try:
                            editor.mark_set("insert", cursor)
                            editor.see(cursor)
                            editor.yview_moveto(scroll)
                        except Exception:
                            pass
                
                if file_info.get("active", False):
                    active_path = path
                    
            except Exception as e:
                logger.warning(f"Session: failed to open {path}: {e}")
        
        # Switch to the previously active tab
        if active_path and hasattr(self.app, 'tab_manager'):
            for i, tab in enumerate(self.app.tab_manager.tabs):
                if tab.file_path == active_path:
                    self.app.tab_manager.switch_tab(i)
                    break
