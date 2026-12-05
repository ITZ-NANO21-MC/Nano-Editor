"""Tests de la ventana de metodología del agente (T-063)."""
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
    root.geometry("1000x700")
    root.update()
    yield root
    try:
        root.destroy()
    except Exception:
        pass


@pytest.fixture
def window_env(ctk_root, tmp_path):
    from ui.methodology_window import MethodologyWindow

    window = MethodologyWindow(ctk_root, tmp_path)
    ctk_root.update()

    yield window, ctk_root, tmp_path

    try:
        window.destroy()
        ctk_root.update()
    except Exception:
        pass


def _select(window, ctk_root, name):
    for item_id, item in window._items.items():
        if item.name == name:
            window.tree.selection_set(item_id)
            window.tree.focus(item_id)
            ctk_root.update()
            return item
    raise AssertionError(f"item not found: {name}")


def test_window_lists_bundle_items(window_env):
    window, _root, _tmp_path = window_env
    kinds = {item.kind for item in window._items.values()}
    assert {"skills", "commands", "agents"} <= kinds
    assert len(window.tree.get_children("")) == len(window._items)


def test_window_toggles_auto_and_creates_override(window_env):
    window, root, tmp_path = window_env
    item = _select(window, root, "spec-driven-development")

    window._toggle_auto()
    root.update()

    workspace_file = (
        tmp_path / ".nano" / "opencode" / "skills" / "spec-driven-development" / "SKILL.md"
    )
    assert workspace_file.exists()
    assert "auto: false" in workspace_file.read_text(encoding="utf-8")
    assert item.name in window.status.cget("text")


def test_window_preview_shows_selected_content(window_env):
    window, root, _tmp_path = window_env
    _select(window, root, "workflow-enforcer")

    content = window.preview.get("1.0", "end-1c")
    assert "Workflow Enforcer" in content
