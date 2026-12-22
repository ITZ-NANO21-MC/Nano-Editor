"""Tests dirigidos del TestExplorer ante cambios de workspace (T-091)."""

import os

import pytest

from core.testing import PASSED, TestResult, TestRunner
from event_bus import Events, event_bus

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


def _make_workspace(base, name, test_name="test_sample"):
    ws = base / name
    tests_dir = ws / "tests"
    tests_dir.mkdir(parents=True)
    (tests_dir / f"{test_name}.py").write_text(f"def {test_name}():\n    assert True\n")
    return ws


def _tree_texts(tree, parent=""):
    texts = []
    for item in tree.get_children(parent):
        texts.append(tree.item(item, "text"))
        texts.extend(_tree_texts(tree, item))
    return texts


def test_workspace_changed_recreates_runner_and_refreshes_tree(ctk_root, tmp_path):
    from ui.test_explorer import TestExplorer

    ws1 = _make_workspace(tmp_path, "ws1", "test_one")
    ws2 = _make_workspace(tmp_path, "ws2", "test_two")

    class FakeApp:
        def __init__(self, runner):
            self.test_runner = runner

    old_runner = TestRunner(root_dir=str(ws1))
    app = FakeApp(old_runner)
    panel = TestExplorer(ctk_root, app=app, runner=old_runner)
    try:
        ctk_root.update_idletasks()
        assert "test_one" in _tree_texts(panel.tree)

        event_bus.emit(Events.WORKSPACE_CHANGED, [str(ws2)])
        ctk_root.update()

        assert panel.runner is not None
        assert panel.runner is not old_runner
        assert panel.runner.root_dir == os.path.abspath(str(ws2))
        assert app.test_runner is panel.runner
        assert panel._on_runner_event not in old_runner._listeners
        assert panel._on_runner_event in panel.runner._listeners

        texts = _tree_texts(panel.tree)
        assert "test_two" in texts
        assert "test_one" not in texts
    finally:
        panel.destroy()
        ctk_root.update()


def test_old_runner_events_are_ignored_after_workspace_changed(ctk_root, tmp_path):
    from ui.test_explorer import TestExplorer

    ws1 = _make_workspace(tmp_path, "ws1", "test_one")
    ws2 = _make_workspace(tmp_path, "ws2", "test_two")

    old_runner = TestRunner(root_dir=str(ws1))
    panel = TestExplorer(ctk_root, runner=old_runner)
    try:
        ctk_root.update_idletasks()
        assert "test_one" in _tree_texts(panel.tree)

        event_bus.emit(Events.WORKSPACE_CHANGED, [str(ws2)])
        ctk_root.update()

        # Simula evento tardío emitido por el runner antiguo.
        old_runner._notify("started", {"target": "old"})
        old_runner._notify(
            "result",
            TestResult(node_id="tests/test_two.py::test_two", status=PASSED),
        )
        ctk_root.update()

        assert panel.status.cget("text") != "Ejecutando tests..."
        assert all(not t.startswith("PASSED:") for t in _tree_texts(panel.tree))
    finally:
        panel.destroy()
        ctk_root.update()


def test_empty_workspace_clears_tree_and_runner_safely(ctk_root, tmp_path):
    from ui.test_explorer import TestExplorer

    ws1 = _make_workspace(tmp_path, "ws1", "test_one")
    old_runner = TestRunner(root_dir=str(ws1))
    panel = TestExplorer(ctk_root, runner=old_runner)
    try:
        ctk_root.update_idletasks()
        assert "test_one" in _tree_texts(panel.tree)

        event_bus.emit(Events.WORKSPACE_CHANGED, [])
        ctk_root.update()

        assert panel.runner is None
        assert panel._on_runner_event not in old_runner._listeners
        assert panel.tree.get_children("") == ()
        assert panel._items == {}

        # Acciones sobre panel sin workspace no lanzan excepciones.
        panel.refresh()
        panel.run_all()
        panel.run_selected()
        panel.stop()
        panel.show_history()
        ctk_root.update()
    finally:
        panel.destroy()
        ctk_root.update()


def test_destroy_unsubscribes_workspace_and_runner_listeners(ctk_root, tmp_path):
    from ui.test_explorer import TestExplorer

    ws1 = _make_workspace(tmp_path, "ws1", "test_one")
    ws2 = _make_workspace(tmp_path, "ws2", "test_two")

    runner = TestRunner(root_dir=str(ws1))
    panel = TestExplorer(ctk_root, runner=runner)
    ctk_root.update_idletasks()

    panel.destroy()
    ctk_root.update()

    ws_listeners = event_bus._listeners.get(Events.WORKSPACE_CHANGED, [])
    assert panel._on_workspace_changed not in ws_listeners
    assert panel._on_runner_event not in runner._listeners

    # Emitir eventos después de destruir no debe lanzar excepciones.
    event_bus.emit(Events.WORKSPACE_CHANGED, [str(ws2)])
    runner._notify("started", {"target": "after_destroy"})
    ctk_root.update()
