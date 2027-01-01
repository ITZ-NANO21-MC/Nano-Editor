"""Tests del backend OpenCode sobre ACP (T-050)."""
import json
from collections import deque
from pathlib import Path

import pytest

from ai.backend import available_backends
from ai.opencode_backend import OpenCodeBackend


class FakeStdout:
    def __init__(self):
        self.lines = deque()

    def push(self, payload):
        self.lines.append(json.dumps(payload, ensure_ascii=False) + "\n")

    def readline(self):
        return self.lines.popleft() if self.lines else ""


class FakeStdin:
    def __init__(self, owner):
        self.owner = owner

    def write(self, line):
        self.owner.on_write(json.loads(line))

    def flush(self):
        pass


class FakeProcess:
    def __init__(self, auth_error=False):
        self.stdin = FakeStdin(self)
        self.stdout = FakeStdout()
        self.stderr = iter(())
        self.requests = []
        self.permission_responses = []
        self.auth_error = auth_error

    def on_write(self, message):
        if "method" not in message:
            self.permission_responses.append(message)
            return
        self.requests.append(message)
        request_id = message.get("id")
        method = message["method"]
        if method == "initialize":
            if self.auth_error:
                self.stdout.push(
                    {"jsonrpc": "2.0", "id": request_id, "error": {"code": -32000, "message": "auth_required"}}
                )
            else:
                self.stdout.push(
                    {
                        "jsonrpc": "2.0",
                        "id": request_id,
                        "result": {"protocolVersion": 1, "agentCapabilities": {}},
                    }
                )
        elif method == "session/new":
            self.stdout.push({"jsonrpc": "2.0", "id": request_id, "result": {"sessionId": "ses_1"}})
        elif method == "session/prompt":
            self.stdout.push(
                {
                    "jsonrpc": "2.0",
                    "id": 99,
                    "method": "session/request_permission",
                    "params": {
                        "sessionId": "ses_1",
                        "toolCall": {"toolCallId": "call_1", "title": "Editar archivo"},
                        "options": [
                            {"optionId": "allow-once", "name": "Allow once", "kind": "allow_once"},
                            {"optionId": "reject-once", "name": "Reject", "kind": "reject_once"},
                        ],
                    },
                }
            )
            self.stdout.push(
                {
                    "jsonrpc": "2.0",
                    "method": "session/update",
                    "params": {
                        "sessionId": "ses_1",
                        "update": {"sessionUpdate": "agent_thought_chunk", "content": {"type": "text", "text": "Penso"}},
                    },
                }
            )
            for text in ("Hola ", "mundo"):
                self.stdout.push(
                    {
                        "jsonrpc": "2.0",
                        "method": "session/update",
                        "params": {
                            "sessionId": "ses_1",
                            "update": {"sessionUpdate": "agent_message_chunk", "content": {"type": "text", "text": text}},
                        },
                    }
                )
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


def _backend(tmp_path, process, **kwargs):
    return OpenCodeBackend(
        workspace_root=str(tmp_path),
        popen_factory=lambda *args, **options: process,
        **kwargs,
    )


def test_backend_sends_acp_handshake_and_absolute_cwd(tmp_path):
    process = FakeProcess()
    backend = _backend(tmp_path, process)
    assert backend._process is None

    result = backend.generate_content("hola", "test/model")
    methods = [item["method"] for item in process.requests]

    assert result == "Hola mundo"
    assert methods == ["initialize", "session/new", "session/prompt"]
    assert process.requests[0]["params"]["protocolVersion"] == 1
    assert process.requests[1]["params"]["cwd"] == str(tmp_path.resolve())
    assert Path(process.requests[1]["params"]["cwd"]).is_absolute()
    assert process.requests[2]["params"]["prompt"] == [{"type": "text", "text": "hola"}]


def test_stream_content_wraps_thought_chunks(tmp_path):
    process = FakeProcess()
    backend = _backend(tmp_path, process)
    assert list(backend.stream_content("hola", "test/model")) == [
        "<thinking>Penso</thinking>",
        "Hola ",
        "mundo",
    ]


def test_permission_is_rejected_by_default(tmp_path):
    process = FakeProcess()
    _backend(tmp_path, process).generate_content("hola", "test/model")
    outcome = process.permission_responses[0]["result"]["outcome"]
    assert outcome == {"outcome": "selected", "optionId": "reject-once"}


def test_permission_callback_can_allow(tmp_path):
    process = FakeProcess()
    backend = _backend(tmp_path, process, permission_callback=lambda params: True)
    backend.generate_content("hola", "test/model")
    outcome = process.permission_responses[0]["result"]["outcome"]
    assert outcome == {"outcome": "selected", "optionId": "allow-once"}


def test_invalid_workspace_and_lazy_registration(tmp_path):
    with pytest.raises(ValueError, match="workspace no válido"):
        OpenCodeBackend(workspace_root=str(tmp_path / "missing"))
    assert "opencode" in available_backends()


def test_auth_required_is_friendly(tmp_path):
    process = FakeProcess(auth_error=True)
    result = _backend(tmp_path, process).generate_content("hola", "test/model")
    assert "opencode auth login" in result


def test_tool_and_permission_events_are_emitted_for_viewer(tmp_path):
    from event_bus import Events, event_bus

    captured = []
    subscribe = [Events.OPENCODE_UPDATE, Events.OPENCODE_PERMISSION_RESOLVED]

    def capture(payload):
        captured.append(payload)

    for event in subscribe:
        event_bus.subscribe(event, capture)
    try:
        process = FakeProcess()
        _backend(tmp_path, process).generate_content("hola", "test/model")
    finally:
        for event in subscribe:
            event_bus.unsubscribe(event, capture)

    kinds = [item.get("sessionUpdate") for item in captured if "sessionUpdate" in item]
    assert "permission_request" in kinds
    assert any("toolCallId" in item for item in captured)
