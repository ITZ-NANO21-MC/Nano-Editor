"""Unit tests for SessionManager."""
import json
import os
import tempfile
import shutil
import pytest


class MockTab:
    def __init__(self, file_path=None):
        self.file_path = file_path
        self.cursor_position = "1.0"
        self.scroll_position = 0.0
        self.content = ""
        self.modified = False


class MockTabManager:
    def __init__(self):
        self.tabs = []
        self.current_tab_index = 0
    
    def get_current_tab(self):
        if self.tabs:
            return self.tabs[self.current_tab_index]
        return None
    
    def switch_to_tab(self, index):
        self.current_tab_index = index


class _Var:
    """Sustituto headless de las variables Tk (sólo get/set)."""

    def __init__(self, value):
        self.value = value

    def get(self):
        return self.value

    def set(self, value):
        self.value = value


class MockSettingsPanel:
    def __init__(self):
        self.font_size_var = _Var(13)
        self.font_family_var = _Var("monospace")
        self.style_var = _Var("monokai")
        self.show_terminal_var = _Var(True)
        self.show_ai_var = _Var(True)
        self.provider_var = _Var("Gemini")
        self.ai_model_var = _Var("gemini-2.0-flash")

    def update_panels(self):
        pass

    def destroy(self):
        pass


class MockWorkspaceManager:
    def __init__(self, folders=None):
        self.folders = folders or []
        self.workspace_file = None

    def clear(self):
        self.folders.clear()
        self.workspace_file = None

    def add_folder(self, path):
        if path not in self.folders:
            self.folders.append(path)

    def save_workspace(self, filepath):
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump({"folders": self.folders}, f)
        self.workspace_file = filepath
        return True

    def load_workspace(self, filepath):
        with open(filepath, encoding="utf-8") as f:
            data = json.load(f)
        self.folders = [p for p in data.get("folders", []) if os.path.exists(p)]
        self.workspace_file = filepath
        return True


class MockSidebar:
    def __init__(self):
        self.current_view = "explorer"
    
    def switch_view(self, view):
        self.current_view = view


class MockApp:
    def __init__(self, workspace_dir):
        self.workspace_manager = MockWorkspaceManager([workspace_dir])
        self.tab_manager = MockTabManager()
        self.settings_panel = MockSettingsPanel()
        self.sidebar = MockSidebar()
        self._geometry = "1400x900"
        self._opened_files = []
    
    def geometry(self, value=None):
        if value:
            self._geometry = value
        return self._geometry
    
    def open_file(self, path):
        self._opened_files.append(path)
        tab = MockTab(path)
        self.tab_manager.tabs.append(tab)
    
    def update_font_size(self, size, family=None):
        self.font_args = (size, family)
    
    def set_syntax_theme(self, theme):
        pass
    
    def destroy(self):
        self.settings_panel.destroy()


@pytest.fixture(autouse=True)
def isolated_global(monkeypatch, tmp_path):
    """Aísla el archivo global del usuario para los tests de workspace."""
    from core.session_manager import SessionManager

    monkeypatch.setattr(
        SessionManager, "LAST_WORKSPACE_FILE", tmp_path / "last_workspace.json"
    )
    return tmp_path


@pytest.fixture
def temp_workspace():
    """Create a temp workspace directory with sample files."""
    temp_dir = tempfile.mkdtemp()
    nano_dir = os.path.join(temp_dir, ".nano")
    os.makedirs(nano_dir, exist_ok=True)
    
    # Create sample files
    for name in ["file1.py", "file2.py", "file3.txt"]:
        with open(os.path.join(temp_dir, name), 'w') as f:
            f.write(f"# {name}\n")
    
    yield temp_dir
    shutil.rmtree(temp_dir)


def test_save_and_restore_session(temp_workspace):
    """Test that a session can be saved and restored."""
    from core.session_manager import SessionManager
    
    # Setup mock app
    app = MockApp(temp_workspace)
    app.tab_manager.tabs = [
        MockTab(os.path.join(temp_workspace, "file1.py")),
        MockTab(os.path.join(temp_workspace, "file2.py")),
    ]
    app.tab_manager.tabs[0].cursor_position = "10.5"
    app.tab_manager.tabs[0].scroll_position = 0.25
    app.tab_manager.current_tab_index = 1  # file2.py is active
    app.settings_panel.font_size_var.set(16)
    app.settings_panel.style_var.set("friendly")
    
    # Save session
    sm = SessionManager(app)
    sm.save_session()
    
    # Verify session file was created
    session_path = sm.session_path
    assert session_path.exists()
    
    with open(session_path, 'r') as f:
        data = json.load(f)
    
    assert len(data["open_files"]) == 2
    assert data["open_files"][0]["cursor"] == "10.5"
    assert data["open_files"][0]["scroll"] == 0.25
    assert data["open_files"][1]["active"] is True
    assert data["ui"]["font_size"] == 16
    assert data["ui"]["syntax_theme"] == "friendly"
    
    # Restore into a fresh app
    app2 = MockApp(temp_workspace)
    sm2 = SessionManager(app2)
    sm2.restore_session()
    
    assert len(app2._opened_files) == 2
    assert app2._opened_files[0].endswith("file1.py")
    assert app2._opened_files[1].endswith("file2.py")
    
    app.destroy()
    app2.destroy()


def test_missing_files_are_skipped(temp_workspace):
    """Test that missing files are gracefully skipped."""
    from core.session_manager import SessionManager
    
    # Create a session with a file that doesn't exist
    nano_dir = os.path.join(temp_workspace, ".nano")
    session_data = {
        "open_files": [
            {"path": os.path.join(temp_workspace, "file1.py"), "cursor": "1.0", "scroll": 0.0, "active": True},
            {"path": os.path.join(temp_workspace, "nonexistent.py"), "cursor": "5.0", "scroll": 0.5, "active": False},
        ],
        "ui": {}
    }
    with open(os.path.join(nano_dir, "session.json"), 'w') as f:
        json.dump(session_data, f)
    
    app = MockApp(temp_workspace)
    sm = SessionManager(app)
    sm.restore_session()
    
    # Only file1.py should be opened
    assert len(app._opened_files) == 1
    assert app._opened_files[0].endswith("file1.py")
    
    app.destroy()


def test_no_session_file(temp_workspace):
    """Test graceful handling when no session file exists."""
    from core.session_manager import SessionManager
    
    app = MockApp(temp_workspace)
    sm = SessionManager(app)
    sm.restore_session()  # Should not crash
    
    assert len(app._opened_files) == 0
    app.destroy()


def test_session_and_workspace_marker_live_in_project_root(temp_workspace, isolated_global):
    """Un solo session.json y su workspace.json junto a él en la raíz."""
    from core.session_manager import SessionManager

    app = MockApp(temp_workspace)
    sm = SessionManager(app)
    sm.save_session()

    assert str(sm.session_path) == os.path.join(temp_workspace, ".nano", "session.json")
    marker = os.path.join(temp_workspace, ".nano", "workspace.json")
    assert os.path.isfile(marker)
    with open(marker, encoding="utf-8") as f:
        assert json.load(f) == {"folders": [temp_workspace]}
    with open(isolated_global / "last_workspace.json", encoding="utf-8") as f:
        assert json.load(f)["last_workspace"] == temp_workspace
    app.destroy()


def test_nano_folder_as_workspace_uses_parent_root(temp_workspace, isolated_global):
    """Si se abre .nano como workspace, no se crea .nano/.nano/session.json."""
    from core.session_manager import SessionManager

    app = MockApp(os.path.join(temp_workspace, ".nano"))
    sm = SessionManager(app)
    assert str(sm.session_path) == os.path.join(temp_workspace, ".nano", "session.json")
    assert not os.path.exists(os.path.join(temp_workspace, ".nano", ".nano", "session.json"))


def test_restore_workspace_uses_last_workspace(temp_workspace, isolated_global):
    """Al arrancar se restaura el último workspace, sin caer en cwd."""
    from core.session_manager import SessionManager

    with open(isolated_global / "last_workspace.json", "w", encoding="utf-8") as f:
        json.dump({"last_workspace": temp_workspace}, f)

    app = MockApp(temp_workspace)
    app.workspace_manager.clear()
    sm = SessionManager(app)
    sm.restore_workspace()

    assert app.workspace_manager.folders == [temp_workspace]


def test_restore_workspace_without_last_leaves_no_workspace(temp_workspace, isolated_global):
    """Sin último workspace no se añade el directorio de la aplicación."""
    from core.session_manager import SessionManager

    app = MockApp(temp_workspace)
    app.workspace_manager.clear()
    sm = SessionManager(app)
    sm.restore_workspace()

    assert app.workspace_manager.folders == []


def test_restore_workspace_loads_project_marker(temp_workspace, isolated_global):
    """El workspace.json del proyecto restaura la lista de carpetas."""
    from core.session_manager import SessionManager

    extra = tempfile.mkdtemp()
    try:
        with open(isolated_global / "last_workspace.json", "w", encoding="utf-8") as f:
            json.dump({"last_workspace": temp_workspace}, f)
        marker = os.path.join(temp_workspace, ".nano", "workspace.json")
        os.makedirs(os.path.dirname(marker), exist_ok=True)
        with open(marker, "w", encoding="utf-8") as f:
            json.dump({"folders": [temp_workspace, extra]}, f)

        app = MockApp(temp_workspace)
        app.workspace_manager.clear()
        SessionManager(app).restore_workspace()

        assert app.workspace_manager.folders == [temp_workspace, extra]
    finally:
        shutil.rmtree(extra)


def test_session_persists_font_family_and_ai_roles(temp_workspace, monkeypatch):
    """T-127: la sesión conserva la fuente y el backend/modelo por función."""
    from config import config
    from core.session_manager import SessionManager

    values = {
        "AI_BACKEND": "opencode",
        "AI_MODEL": "gemini/gemini-2.0-flash",
        "OPENCODE_MODEL": "opencode/big-pickle",
        "AUTOCOMPLETE_BACKEND": "opencode-cli",
        "AUTOCOMPLETE_MODEL": "opencode/big-pickle",
        "SNIPPET_BACKEND": "litellm",
    }
    monkeypatch.setattr(config, "get", lambda key, default=None: values.get(key, default))
    monkeypatch.setattr(config, "set", lambda key, value: values.__setitem__(key, str(value)))

    app = MockApp(temp_workspace)
    app.settings_panel.font_size_var.set(16)
    app.settings_panel.font_family_var.set("Consolas")
    sm = SessionManager(app)
    sm.save_session()

    data = json.loads(sm.session_path.read_text(encoding="utf-8"))
    assert data["ui"]["font_family"] == "Consolas"
    assert data["ui"]["ai"]["backend"] == "opencode"
    assert data["ui"]["ai"]["roles"]["autocomplete"] == {
        "backend": "opencode-cli", "model": "opencode/big-pickle",
    }

    app2 = MockApp(temp_workspace)
    sm2 = SessionManager(app2)
    sm2.restore_session()

    assert app2.settings_panel.font_size_var.get() == 16
    assert app2.settings_panel.font_family_var.get() == "Consolas"
    assert app2.font_args == (16, "Consolas")
    assert config.get("AUTOCOMPLETE_BACKEND") == "opencode-cli"

    app.destroy()
    app2.destroy()


def test_session_roundtrip_font_appearance_and_backends(temp_workspace, monkeypatch):
    """T-098: round-trip de fuente, apariencia, backend global y roles."""
    import customtkinter as ctk
    from config import config
    from core.session_manager import SessionManager

    modes = {"value": "Light"}
    applied = []

    def fake_set(mode):
        applied.append(str(mode))
        modes["value"] = str(mode)

    monkeypatch.setattr(ctk, "get_appearance_mode", lambda: modes["value"])
    monkeypatch.setattr(ctk, "set_appearance_mode", fake_set)

    values = {
        "AI_BACKEND": "opencode",
        "AI_MODEL": "gemini/gemini-2.0-flash",
        "OPENCODE_MODEL": "opencode/big-pickle",
        "AGENT_BACKEND": "opencode-cli",
        "AGENT_MODEL": "opencode/big-pickle",
    }
    monkeypatch.setattr(config, "get", lambda key, default=None: values.get(key, default))
    monkeypatch.setattr(config, "set", lambda key, value: values.__setitem__(key, str(value)))

    app = MockApp(temp_workspace)
    app.settings_panel.font_family_var.set("DejaVu Sans Mono")
    sm = SessionManager(app)
    sm.save_session()

    data = json.loads(sm.session_path.read_text(encoding="utf-8"))
    assert data["ui"]["font_family"] == "DejaVu Sans Mono"
    assert data["ui"]["appearance_mode"] == "Light"
    assert data["ui"]["ai"]["backend"] == "opencode"
    assert data["ui"]["ai"]["opencode_model"] == "opencode/big-pickle"
    assert data["ui"]["ai"]["roles"]["agent"] == {
        "backend": "opencode-cli", "model": "opencode/big-pickle",
    }

    modes["value"] = "Dark"
    values["AI_BACKEND"] = "litellm"
    values["AGENT_BACKEND"] = "litellm"
    app2 = MockApp(temp_workspace)
    SessionManager(app2).restore_session()

    assert applied == ["Light"]
    assert app2.settings_panel.font_family_var.get() == "DejaVu Sans Mono"
    assert app2.font_args == (app2.settings_panel.font_size_var.get(), "DejaVu Sans Mono")
    assert config.get("AI_BACKEND") == "opencode"
    assert config.get("OPENCODE_MODEL") == "opencode/big-pickle"
    assert config.get("AGENT_BACKEND") == "opencode-cli"

    app.destroy()
    app2.destroy()


def test_session_restore_old_file_and_headless_appearance(temp_workspace, monkeypatch):
    """T-098: sesiones antiguas y fallo de customtkinter no impiden restaurar."""
    import customtkinter as ctk
    from core.session_manager import SessionManager

    monkeypatch.setattr(ctk, "get_appearance_mode", lambda: (_ for _ in ()).throw(RuntimeError("no display")))
    monkeypatch.setattr(ctk, "set_appearance_mode", lambda mode: (_ for _ in ()).throw(RuntimeError("no display")))

    path = SessionManager(MockApp(temp_workspace)).session_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps({"ui": {"font_size": 15, "font_family": "Consolas", "appearance_mode": "corrupto"}}),
        encoding="utf-8",
    )

    app = MockApp(temp_workspace)
    SessionManager(app).restore_session()

    assert app.settings_panel.font_size_var.get() == 15
    assert app.settings_panel.font_family_var.get() == "Consolas"
    assert app.font_args == (15, "Consolas")
    app.destroy()
