"""Tests de auto-inyección de skills de OpenCode (T-053)."""
import json
import os
from collections import deque
from pathlib import Path

import pytest
import tkinter as tk

from ai.opencode_catalog import OpenCodeCatalog, OpenCodeItem, select_auto_skills
from config import config
from event_bus import Events, event_bus


def _skill(path: Path, name: str, description: str, auto: bool = True) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    flag = "true" if auto else "false"
    path.write_text(
        f"---\nname: {name}\ndescription: {description}\nauto: {flag}\n---\nContenido de {name}\n",
        encoding="utf-8",
    )
    return path


@pytest.fixture
def isolated_catalog(monkeypatch, tmp_path):
    empty = tmp_path / "empty"
    empty.mkdir()
    monkeypatch.setattr("ai.opencode_catalog.DEFAULT_BUNDLE_DIR", empty)
    monkeypatch.setattr(
        "ai.opencode_catalog.os.path.expanduser",
        lambda value: str(tmp_path / "home") if value == "~" else value,
    )
    config.set("AI_SKILLS_AUTO", "true")
    config.set("AI_SKILLS_AUTO_LIMIT", "2")
    yield tmp_path
    config.set("AI_SKILLS_AUTO", "true")
    config.set("AI_SKILLS_AUTO_LIMIT", "2")


def _item(name, description, auto=True):
    return OpenCodeItem("skills", name, description, Path(f"/tmp/{name}.md"), "workspace", auto)


def test_select_auto_skills_limits_and_excludes_manual():
    items = [
        _item("angular", "Angular standalone components"),
        _item("testing", "Pytest testing"),
        _item("other", "Unrelated task"),
        _item("manual", "Angular manual", auto=False),
    ]
    selected = select_auto_skills(items, "angular testing", excluded=["angular"], limit=2)
    assert [item.name for item in selected] == ["testing"]
    assert select_auto_skills(items, "nothing", limit=2) == []


def test_auto_prefix_uses_manual_then_auto(isolated_catalog):
    workspace = isolated_catalog
    _skill(workspace / ".opencode" / "skills" / "angular" / "SKILL.md", "angular", "Angular")
    _skill(workspace / ".opencode" / "skills" / "testing" / "SKILL.md", "testing", "Pytest")
    catalog = OpenCodeCatalog(workspace)
    prefix, auto = catalog.auto_prefix("angular testing", limit=2)
    assert prefix == "/angular\n/testing\n"
    assert [item.name for item in auto] == ["angular", "testing"]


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
            self.stdout.push({"jsonrpc": "2.0", "id": request_id, "result": {"stopReason": "end_turn"}})

    def poll(self):
        return None

    def terminate(self):
        pass

    def wait(self, timeout=None):
        return 0

    def kill(self):
        pass


def test_backend_injects_and_notifies_once(isolated_catalog):
    from ai.opencode_backend import OpenCodeBackend

    _skill(isolated_catalog / ".opencode" / "skills" / "angular" / "SKILL.md", "angular", "Angular")
    process = FakeProcess()
    backend = OpenCodeBackend(
        workspace_root=str(isolated_catalog),
        popen_factory=lambda *args, **options: process,
    )
    seen = []

    def listener(payload):
        seen.append(payload)

    event_bus.subscribe(Events.OPENCODE_SKILLS_AUTO, listener)
    try:
        backend.generate_content("angular", "test/model")
        backend.generate_content("angular", "test/model")
    finally:
        event_bus.unsubscribe(Events.OPENCODE_SKILLS_AUTO, listener)

    prompts = [item["params"]["prompt"][0]["text"] for item in process.requests if item["method"] == "session/prompt"]
    assert prompts == ["/angular\nangular", "/angular\nangular"]
    assert seen == [{"skills": ["angular"]}]


def test_auto_can_be_disabled(isolated_catalog):
    from ai.opencode_backend import OpenCodeBackend

    config.set("AI_SKILLS_AUTO", "false")
    _skill(isolated_catalog / ".opencode" / "skills" / "angular" / "SKILL.md", "angular", "Angular")
    process = FakeProcess()
    backend = OpenCodeBackend(
        workspace_root=str(isolated_catalog),
        popen_factory=lambda *args, **options: process,
    )
    backend.generate_content("angular", "test/model")
    prompt = [item for item in process.requests if item["method"] == "session/prompt"][0]
    assert prompt["params"]["prompt"][0]["text"] == "angular"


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


def test_agent_panel_shows_auto_notice(ctk_root):
    from ui.agent_panel import AgentPanel

    panel = AgentPanel(ctk_root)
    ctk_root.update()
    try:
        event_bus.emit(Events.OPENCODE_SKILLS_AUTO, {"skills": ["angular", "testing"]})
        ctk_root.update()
        texts = [
            child.cget("text")
            for frame in panel.trace_view.winfo_children()
            for child in frame.winfo_children()
        ]
        assert any("angular, testing" in text for text in texts)
    finally:
        panel.destroy()
        ctk_root.update()
