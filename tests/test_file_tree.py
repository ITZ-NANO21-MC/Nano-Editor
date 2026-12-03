"""Tests de regresión del file tree (T-058)."""

import os

import pytest

pytestmark = pytest.mark.skipif(
    not os.environ.get("DISPLAY"),
    reason="Requiere un display X11 (variable DISPLAY)",
)


@pytest.fixture(scope="module")
def ctk_root():
    import customtkinter as ctk

    root = ctk.CTk()
    root.withdraw()
    yield root
    try:
        root.destroy()
    except Exception:
        pass


@pytest.fixture
def tree_env(ctk_root, tmp_path):
    from ui.file_tree import VSCodeFileTree

    workspace = tmp_path / "workspace"
    workspace.mkdir()
    (workspace / "pkg").mkdir()
    (workspace / "pkg" / "mod.py").write_text("print('ok')\n")
    (workspace / "root.py").write_text("x = 1\n")

    class FakeTab:
        def __init__(self, path=None):
            self.file_path = path

    class FakeTabManager:
        def __init__(self):
            self.current = FakeTab()

        def get_current_tab(self):
            return self.current

    class FakeWorkspaceManager:
        def __init__(self, folders):
            self.folders = folders

        def get_folders(self):
            return list(self.folders)

    class FakeSourcePanel:
        def update_repo_path(self, _path):
            pass

    class FakeApp:
        tab_manager = FakeTabManager()
        workspace_manager = FakeWorkspaceManager([str(workspace)])
        source_panel = FakeSourcePanel()

    tree = VSCodeFileTree(ctk_root, FakeApp())
    tree.pack()
    ctk_root.update_idletasks()
    ctk_root.update()

    yield tree, ctk_root, workspace, FakeApp

    try:
        tree.destroy()
        ctk_root.update()
    except Exception:
        pass


def _selected_path(tree):
    sel = tree.tree.selection()
    if not sel:
        return None
    values = tree.tree.item(sel[0], "values")
    return values[0] if values else None


def test_reveal_file_selects_file_in_workspace(tree_env):
    tree, root, workspace, _app = tree_env
    target = workspace / "pkg" / "mod.py"

    tree.reveal_file(str(target))
    root.update()

    assert _selected_path(tree) == str(target)


def test_reveal_file_ignores_outside_workspace(tree_env):
    tree, root, workspace, _app = tree_env
    inside = workspace / "root.py"
    outside = workspace.parent / "outside.py"
    outside.write_text("x\n")

    tree.reveal_file(str(inside))
    root.update()
    tree.reveal_file(str(outside))
    root.update()

    assert _selected_path(tree) == str(inside)


def test_tab_changed_event_reveals_file(tree_env):
    from event_bus import Events, event_bus

    tree, root, workspace, app = tree_env
    target = workspace / "root.py"

    class Tab:
        file_path = str(target)

    app.tab_manager.current = Tab()
    event_bus.emit(Events.TAB_CHANGED, Tab())
    root.update()

    assert _selected_path(tree) == str(target)


def test_workspace_changed_refreshes_tree(tree_env, tmp_path):
    from event_bus import Events, event_bus

    tree, root, _workspace, app = tree_env
    new_ws = tmp_path / "newws"
    new_ws.mkdir()
    (new_ws / "hello.txt").write_text("hi\n")
    app.workspace_manager.folders = [str(new_ws)]

    event_bus.emit(Events.WORKSPACE_CHANGED, [str(new_ws)])
    root.update()

    root_items = tree.tree.get_children("")
    assert len(root_items) == 1
    assert tree.tree.item(root_items[0], "values")[0] == str(new_ws)
