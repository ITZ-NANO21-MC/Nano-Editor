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


def test_explorer_header_buttons_exist(tree_env):
    tree, _root, _workspace, _app = tree_env
    assert hasattr(tree, "new_file_btn")
    assert hasattr(tree, "new_folder_btn")
    assert hasattr(tree, "refresh_btn")


def test_new_file_button_creates_file_in_selected_folder(tree_env, monkeypatch):
    from tkinter import simpledialog

    tree, root, workspace, _app = tree_env
    pkg_dir = workspace / "pkg"
    pkg_item = tree._find_child_by_path(tree.tree.get_children("")[0], str(pkg_dir))
    assert pkg_item is not None
    tree.tree.selection_set(pkg_item)

    monkeypatch.setattr(simpledialog, "askstring", lambda *a, **kw: "created.py")
    tree.new_file_btn.invoke()
    root.update()

    created = pkg_dir / "created.py"
    assert created.is_file()
    assert _selected_path(tree) == str(created)


def test_new_folder_button_creates_folder_in_workspace_root(tree_env, monkeypatch):
    from tkinter import simpledialog

    tree, root, workspace, _app = tree_env
    monkeypatch.setattr(simpledialog, "askstring", lambda *a, **kw: "new_dir")
    tree.new_folder_btn.invoke()
    root.update()

    created = workspace / "new_dir"
    assert created.is_dir()
    assert _selected_path(tree) == str(created)


def test_refresh_button_reloads_disk_changes(tree_env):
    tree, root, workspace, _app = tree_env
    external = workspace / "added_on_disk.py"
    external.write_text("y = 2\n")

    tree.refresh_btn.invoke()
    root.update()

    root_item = tree.tree.get_children("")[0]
    assert tree._find_child_by_path(root_item, str(external)) is not None


def test_watcher_schedules_2s_poll_and_detects_disk_changes(tree_env):
    tree, root, workspace, _app = tree_env
    assert tree.WATCH_INTERVAL_MS == 2000
    assert tree._watch_after_id is not None

    external = workspace / "watched_file.py"
    external.write_text("z = 3\n")
    tree._poll_workspace_changes()
    root.update()

    root_item = tree.tree.get_children("")[0]
    assert tree._find_child_by_path(root_item, str(external)) is not None


def test_destroy_cancels_watcher_and_unsubscribes(tree_env, monkeypatch, tmp_path):
    from event_bus import Events, event_bus

    tree, root, _workspace, _app = tree_env
    cancelled = []
    original_after_cancel = tree.after_cancel

    def spy_cancel(after_id):
        cancelled.append(after_id)
        return original_after_cancel(after_id)

    monkeypatch.setattr(tree, "after_cancel", spy_cancel)
    scheduled_id = tree._watch_after_id
    assert scheduled_id is not None
    handlers = list(tree._bus_handlers)

    tree.destroy()
    root.update()

    assert scheduled_id in cancelled
    assert tree._watch_after_id is None
    assert tree._destroyed is True
    for event, handler in handlers:
        assert handler not in event_bus._listeners.get(event, [])
    event_bus.emit(Events.WORKSPACE_CHANGED, [str(tmp_path)])  # sin errores ni callbacks muertos


def test_cascade_destroy_cleans_watcher_and_subscriptions(tree_env):
    from event_bus import Events, event_bus

    tree, root, _workspace, _app = tree_env
    handlers = list(tree._bus_handlers)

    tree.event_generate("<Destroy>")
    root.update()

    assert tree._destroyed is True
    assert tree._watch_after_id is None
    for event, handler in handlers:
        assert handler not in event_bus._listeners.get(event, [])


def test_watcher_differential_sync_preserves_open_and_selection(tree_env, tmp_path):
    from event_bus import Events, event_bus

    tree, root, workspace, _app = tree_env
    opened = []
    listener = lambda folder: opened.append(folder)
    event_bus.subscribe(Events.FOLDER_OPENED, listener)
    try:
        pkg = workspace / "pkg"
        pkg_item = tree._find_child_by_path(tree.tree.get_children("")[0], str(pkg))
        tree._ensure_loaded(pkg_item, str(pkg))
        selected = pkg / "mod.py"
        tree.reveal_file(str(selected))
        root.update()
        opened.clear()

        external = workspace / "added_by_watcher.py"
        external.write_text("z = 3\n")
        removed = pkg / "mod.py"
        removed.unlink()
        tree._poll_workspace_changes()
        root.update()

        assert opened == []  # no reemite FOLDER_OPENED ni reinicia el cwd de la terminal
        assert tree.tree.item(pkg_item, "open")
        assert tree._find_child_by_path(tree.tree.get_children("")[0], str(external)) is not None
        assert tree._find_child_by_path(pkg_item, str(removed)) is None
    finally:
        event_bus.unsubscribe(Events.FOLDER_OPENED, listener)


@pytest.mark.parametrize("name", ["", ".", "..", "../escape.txt", "/tmp/abs.txt", "bad\0name"])
def test_resolve_new_entry_path_rejects_unsafe_names(tree_env, name):
    tree, _root, workspace, _app = tree_env
    assert tree._resolve_new_entry_path(str(workspace), name) is None


def test_resolve_new_entry_path_rejects_symlink_escape(tree_env, tmp_path):
    tree, _root, workspace, _app = tree_env
    outside = tmp_path / "outside"
    outside.mkdir()
    link = workspace / "link_out"
    link.symlink_to(outside, target_is_directory=True)
    assert tree._resolve_new_entry_path(str(link), "escape.txt") is None
    assert tree._resolve_new_entry_path(str(workspace), "link_out/escape.txt") is None


def test_reveal_file_keeps_workspace_root_when_selecting_subfolder_file(tree_env):
    tree, root, workspace, app = tree_env
    nested = workspace / "pkg" / "mod.py"

    result = tree.reveal_file(str(nested))
    root.update()

    assert result is True
    assert _selected_path(tree) == str(nested)
    assert tree.current_path == str(workspace)
    assert app.workspace_manager.get_folders() == [str(workspace)]
    root_items = tree.tree.get_children("")
    assert len(root_items) == 1
    assert tree.tree.item(root_items[0], "values")[0] == str(workspace)


def test_file_handler_open_file_does_not_replace_root_with_subfolder(tree_env):
    from core.file_handler import FileHandler

    tree, root, workspace, app = tree_env
    nested = workspace / "pkg" / "mod.py"

    class FakeTextArea:
        pass

    class FakeLineNumbers:
        def set_current_file(self, _path):
            pass

    class DummyTab:
        def __init__(self, path):
            self.file_path = path
            self.content = ""

    class DummyTabManager:
        def __init__(self):
            self.tabs = []
            self.line_numbers = FakeLineNumbers()
            self.text_area = FakeTextArea()

        def new_tab(self, path):
            self.tabs.append(DummyTab(path))
            return len(self.tabs) - 1

        def switch_tab(self, _idx):
            pass

    class DummyStatusBar:
        def set_file_path(self, _path):
            pass

    class DummyEditor(FileHandler):
        def __init__(self):
            self.tab_manager = DummyTabManager()
            self.status_bar = DummyStatusBar()
            self.file_tree = tree
            self.current_file = None

    editor = DummyEditor()
    editor.open_file(str(nested))
    root.update()

    assert tree.current_path == str(workspace)
    assert app.workspace_manager.get_folders() == [str(workspace)]
    assert _selected_path(tree) == str(nested)
