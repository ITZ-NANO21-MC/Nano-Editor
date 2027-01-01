"""T-075: conexión automática del servidor MCP de NanoEditor a OpenCode."""
import json
import os
import sys

import pytest

from ai import nano_mcp_config
from ai.nano_mcp_config import SERVER_NAME, acp_mcp_servers, mcp_config_content
from ai.nano_mcp_server import NanoMcpServer
from ai.tools import ToolRegistry


def test_mcp_config_content_injects_nanoeditor_server():
    content = mcp_config_content()
    server = content["mcp"]["servers"][SERVER_NAME]
    assert server["type"] == "local"
    assert server["enabled"] is True
    assert server["command"][:2] == [sys.executable or "python3", "-m"]
    assert server["command"][2] == "ai.nano_mcp_server"
    assert "PYTHONPATH" in server["environment"]
    assert str(nano_mcp_config.PROJECT_ROOT) in server["environment"]["PYTHONPATH"]


def test_mcp_config_content_preserves_existing_settings():
    base = {
        "theme": "dark",
        "mcp": {"servers": {"nano-bus": {"type": "local", "command": ["python3", "-m", "nano_bus.server"]}}},
    }
    content = mcp_config_content(base)
    assert content["theme"] == "dark"
    assert "nano-bus" in content["mcp"]["servers"]
    assert SERVER_NAME in content["mcp"]["servers"]


def test_acp_mcp_servers_shape():
    servers = acp_mcp_servers()
    assert len(servers) == 1
    entry = servers[0]
    assert entry["name"] == SERVER_NAME
    assert entry["args"] == ["-m", "ai.nano_mcp_server"]
    env = {item["name"]: item["value"] for item in entry["env"]}
    assert "PYTHONPATH" in env


def test_cli_backend_exports_opencode_config_content(tmp_path):
    from ai.opencode_cli_backend import OpenCodeCliBackend

    script = tmp_path / "dump_env.py"
    script.write_text(
        "import json, pathlib, sys\n"
        "content = json.loads(__import__('os').environ['OPENCODE_CONFIG_CONTENT'])\n"
        "pathlib.Path(sys.argv[sys.argv.index('--dump') + 1]).write_text(json.dumps(content))\n"
        "print(json.dumps({'type': 'step_finish', 'reason': 'stop'}))\n",
        encoding="utf-8",
    )
    out = tmp_path / "config.json"
    backend = OpenCodeCliBackend(
        command=[sys.executable, str(script), "run", "--dump", str(out)],
        workspace_root=str(tmp_path),
        config_content=mcp_config_content(),
    )
    backend.generate_content("hola", "opencode/hy4-flash-free")
    content = json.loads(out.read_text(encoding="utf-8"))
    assert SERVER_NAME in content["mcp"]["servers"]


def test_opencode_cli_factory_injects_mcp_config():
    from ai.backend import get_backend, reset_backends

    reset_backends()
    try:
        backend = get_backend("opencode-cli")
        assert SERVER_NAME in backend.config_content["mcp"]["servers"]
    finally:
        reset_backends()


def test_acp_session_new_sends_mcp_servers(tmp_path):
    from ai.opencode_backend import OpenCodeBackend

    class FakeStdout:
        def __init__(self):
            self.lines = []

        def push(self, payload):
            self.lines.append(json.dumps(payload, ensure_ascii=False) + "\n")

        def readline(self):
            return self.lines.pop(0) if self.lines else ""

    class FakeProcess:
        def __init__(self):
            self.stdout = FakeStdout()
            self.stdin = self
            self.stderr = iter(())
            self.requests = []

        def write(self, line):
            message = json.loads(line)
            self.requests.append(message)
            method = message.get("method")
            req_id = message.get("id")
            if method == "initialize":
                self.stdout.push({"jsonrpc": "2.0", "id": req_id, "result": {"protocolVersion": 1}})
            elif method == "session/new":
                self.stdout.push({"jsonrpc": "2.0", "id": req_id, "result": {"sessionId": "ses_mcp"}})
            elif method == "session/prompt":
                self.stdout.push({"jsonrpc": "2.0", "id": req_id, "result": {"stopReason": "end_turn"}})

        def flush(self):
            pass

        def poll(self):
            return None

        def terminate(self):
            pass

        def wait(self, timeout=None):
            return 0

        def kill(self):
            pass

    process = FakeProcess()
    backend = OpenCodeBackend(
        workspace_root=str(tmp_path),
        popen_factory=lambda *args, **options: process,
    )
    backend.generate_content("hola", "test/model")
    session_new = next(item for item in process.requests if item.get("method") == "session/new")
    assert session_new["params"]["mcpServers"] == acp_mcp_servers()


@pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="Requiere DISPLAY")
def test_ai_session_panel_injects_mcp_config(tmp_path):
    import customtkinter as ctk

    from ui.ai_session_panel import AISessionPanel

    script = tmp_path / "panel_cli.py"
    script.write_text(
        "import json, pathlib, sys\n"
        "content = json.loads(__import__('os').environ['OPENCODE_CONFIG_CONTENT'])\n"
        "pathlib.Path(sys.argv[sys.argv.index('--dump') + 1]).write_text(json.dumps(content))\n"
        "print(json.dumps({'type': 'text', 'sessionID': 'ses_panel',"
        " 'part': {'type': 'text', 'text': 'ok'}}))\n"
        "print(json.dumps({'type': 'step_finish', 'reason': 'stop'}))\n",
        encoding="utf-8",
    )
    root = ctk.CTk()
    root.withdraw()
    out = tmp_path / "panel_config.json"
    panel = AISessionPanel(root, gemini_client=object(), context_provider=lambda: "", app=None)
    try:
        panel.configure_opencode(
            command=[sys.executable, str(script), "run", "--dump", str(out)],
            model="opencode/hy4-flash-free",
        )
        assert SERVER_NAME in panel._config_content["mcp"]["servers"]
        panel.set_mode("OpenCode")
        panel.opencode_input.insert(0, "hola")
        panel._send_prompt()
        for _ in range(100):
            root.update()
            if out.exists():
                break
            import time
            time.sleep(0.02)
        assert out.exists()
        content = json.loads(out.read_text(encoding="utf-8"))
        assert SERVER_NAME in content["mcp"]["servers"]
    finally:
        panel.destroy()
        root.destroy()


def _unsafe_registry(calls):
    registry = ToolRegistry(subscribe_to_events=False)
    registry.register_tool(
        name="fs_write_file",
        func=lambda path="": calls.append(path) or f"written:{path}",
        description="Escribir archivo",
        parameters={"type": "object", "properties": {"path": {"type": "string"}}},
    )
    return registry


def test_mcp_approval_denied_by_default():
    calls = []
    server = NanoMcpServer(registry=_unsafe_registry(calls))
    result = server.handle_request(
        {"id": 1, "method": "tools/call", "params": {"name": "fs_write_file", "arguments": {"path": "a.txt"}}}
    )["result"]
    assert result["isError"] is True
    assert "denied" in result["content"][0]["text"]
    assert calls == []


def test_mcp_approval_granted_executes_tool():
    calls = []
    server = NanoMcpServer(
        registry=_unsafe_registry(calls),
        approval_callback=lambda name, args: True,
    )
    result = server.handle_request(
        {"id": 2, "method": "tools/call", "params": {"name": "fs_write_file", "arguments": {"path": "a.txt"}}}
    )["result"]
    assert result["isError"] is False
    assert "written:a.txt" in result["content"][0]["text"]
    assert calls == ["a.txt"]
