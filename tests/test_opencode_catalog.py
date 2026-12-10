"""Tests del catálogo de OpenCode y selección manual (T-052)."""
import json
import os
import time
from collections import deque
from pathlib import Path

import pytest

from ai.opencode_catalog import (
    OpenCodeCatalog,
    build_prompt_prefix,
    load_catalog,
    load_selection,
    selected_items,
    set_selected,
    toggle_selected,
)
from event_bus import Events, event_bus


def _write(path: Path, name: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        f"---\nname: {name}\ndescription: Demo {name}\n---\nContenido de {name}\n",
        encoding="utf-8",
    )
    return path


class _Stdout:
    def __init__(self):
        self.lines = deque()

    def push(self, payload):
        self.lines.append(json.dumps(payload, ensure_ascii=False) + "\n")

    def readline(self):
        return self.lines.popleft() if self.lines else ""


class _Stdin:
    def __init__(self, owner):
        self.owner = owner

    def write(self, line):
        self.owner.on_write(json.loads(line))

    def flush(self):
        pass


class FakeProcess:
    def __init__(self):
        self.stdin = _Stdin(self)
        self.stdout = _Stdout()
        self.stderr = iter(())
        self.requests = []

    def on_write(self, message):
        if "method" not in message:
            return
        self.requests.append(message)
        request_id = message.get("id")
        if message["method"] == "initialize":
            self.stdout.push(
                {"jsonrpc": "2.0", "id": request_id, "result": {"protocolVersion": 1, "agentCapabilities": {}}}
            )
        elif message["method"] == "session/new":
            self.stdout.push({"jsonrpc": "2.0", "id": request_id, "result": {"sessionId": "ses_1"}})
        elif message["method"] == "session/prompt":
            self.stdout.push(
                {"jsonrpc": "2.0", "id": request_id, "result": {"stopReason": "end_turn"}}
            )

    def poll(self):
        return None

    def terminate(self):
        pass

    def wait(self, timeout=None):
        return 0

    def kill(self):
        pass


@pytest.fixture
def catalog_roots(monkeypatch, tmp_path):
    home = tmp_path / "home"
    global_root = home / ".config" / "opencode"
    _write(global_root / "skills" / "global-demo" / "SKILL.md", "global-demo")
    _write(global_root / "commands" / "global-cmd.md", "global-cmd")
    monkeypatch.setattr(
        "ai.opencode_catalog.os.path.expanduser",
        lambda value: str(home) if value == "~" else value,
    )
    return tmp_path, global_root


def test_load_catalog_merges_global_and_workspace(catalog_roots):
    workspace, global_root = catalog_roots
    _write(workspace / ".opencode" / "skills" / "local-demo" / "SKILL.md", "local-demo")
    _write(workspace / ".opencode" / "commands" / "local-cmd.md", "local-cmd")

    items = load_catalog(workspace)
    by_name = {item.name: item for item in items}

    assert by_name["global-demo"].source == "global"
    assert by_name["global-cmd"].source == "global"
    assert by_name["local-demo"].source == "workspace"
    assert by_name["local-cmd"].source == "workspace"
    assert global_root.exists()


def test_selection_builds_prompt_prefix(catalog_roots):
    workspace, _ = catalog_roots
    _write(workspace / ".opencode" / "skills" / "local-demo" / "SKILL.md", "local-demo")
    set_selected(workspace, "skills", ["local-demo"])
    items = selected_items(load_catalog(workspace), workspace)
    assert build_prompt_prefix(items) == "/local-demo\n"


def test_toggle_selection_roundtrip(catalog_roots):
    workspace, _ = catalog_roots
    toggle_selected(workspace, "commands", "global-cmd")
    assert load_selection(workspace)["commands"] == ["global-cmd"]
    toggle_selected(workspace, "commands", "global-cmd")
    assert load_selection(workspace)["commands"] == []


def test_catalog_refresh_detects_changes_and_emits(catalog_roots):
    workspace, _ = catalog_roots
    _write(workspace / ".opencode" / "skills" / "cambio" / "SKILL.md", "cambio")
    catalog = OpenCodeCatalog(workspace)
    assert not catalog.has_changed()

    _write(workspace / ".opencode" / "skills" / "nuevo" / "SKILL.md", "nuevo")
    assert catalog.has_changed()

    seen = []

    def listener(payload):
        seen.append(payload)

    event_bus.subscribe(Events.OPENCODE_CATALOG_RELOADED, listener)
    try:
        catalog.refresh()
    finally:
        event_bus.unsubscribe(Events.OPENCODE_CATALOG_RELOADED, listener)

    assert not catalog.has_changed()
    assert seen and seen[0]["count"] == len(catalog.items)


def test_backend_prepends_selected_skill(catalog_roots):
    from ai.opencode_backend import OpenCodeBackend

    workspace, _ = catalog_roots
    _write(workspace / ".opencode" / "skills" / "local-demo" / "SKILL.md", "local-demo")
    set_selected(workspace, "skills", ["local-demo"])
    process = FakeProcess()
    backend = OpenCodeBackend(
        workspace_root=str(workspace),
        popen_factory=lambda *args, **options: process,
    )

    backend.generate_content("hola", "test/model")
    text = process.requests[-1]["params"]["prompt"][0]["text"]
    assert text == "/local-demo\nhola"


pytestmark = pytest.mark.skipif(
    not os.environ.get("DISPLAY"),
    reason="Requiere un display X11 (variable DISPLAY)",
)


@pytest.fixture(scope="module")
def ctk_root():
    import customtkinter as ctk

    root = ctk.CTk()
    root.geometry("900x600")
    root.update()
    yield root
    try:
        root.destroy()
    except Exception:
        pass


def test_catalog_window_toggles_selection(ctk_root, catalog_roots):
    from ui.opencode_catalog_window import OpenCodeCatalogWindow

    workspace, _ = catalog_roots
    _write(workspace / ".opencode" / "skills" / "local-demo" / "SKILL.md", "local-demo")
    window = OpenCodeCatalogWindow(ctk_root, workspace)
    for _ in range(100):
        ctk_root.update()
        if not window._refreshing:
            break
        time.sleep(0.02)
    try:
        target = None
        for item_id, item in window._items.items():
            if item.name == "local-demo":
                target = item_id
                break
        assert target is not None
        window.tree.selection_set(target)
        window._toggle(True)
        ctk_root.update()
        assert "local-demo" in load_selection(workspace)["skills"]
    finally:
        window.destroy()
        ctk_root.update()
