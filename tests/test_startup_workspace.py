"""T-120: el arranque restaura el workspace antes de construir los paneles."""
import json
from types import SimpleNamespace

from core.editor_view import App
from core.session_manager import SessionManager
from core.workspace.workspace_manager import WorkspaceManager


def test_init_workspace_early_restores_last_workspace(tmp_path, monkeypatch):
    last_file = tmp_path / "last_workspace.json"
    monkeypatch.setattr(SessionManager, "LAST_WORKSPACE_FILE", last_file)
    workspace = tmp_path / "proyecto"
    workspace.mkdir()
    last_file.write_text(
        json.dumps({"last_workspace": str(workspace)}), encoding="utf-8"
    )

    stub = SimpleNamespace()  # sin workspace_manager ni paneles creados
    App._init_workspace_early(stub)

    assert isinstance(stub.workspace_manager, WorkspaceManager)
    assert isinstance(stub.session_manager, SessionManager)
    assert stub.workspace_manager.folders == [str(workspace)]
    assert str(stub.session_manager.session_path) == str(
        workspace / ".nano" / "session.json"
    )


def test_init_workspace_early_without_last_has_no_workspace(tmp_path, monkeypatch):
    monkeypatch.setattr(
        SessionManager, "LAST_WORKSPACE_FILE", tmp_path / "missing.json"
    )
    stub = SimpleNamespace()

    App._init_workspace_early(stub)

    assert stub.workspace_manager.folders == []
