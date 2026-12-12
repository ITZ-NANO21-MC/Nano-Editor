"""Tests del servidor MCP que expone las tools de NanoEditor."""
from ai.nano_mcp_server import NanoMcpServer
from ai.tools import ToolRegistry


def _registry():
    registry = ToolRegistry(subscribe_to_events=False)
    calls = []
    registry.register_tool(
        name="nano_test",
        func=lambda value="": calls.append(value) or f"ok:{value}",
        description="Herramienta de prueba",
        parameters={"type": "object", "properties": {"value": {"type": "string"}}},
    )
    return registry, calls


def test_tools_list_exposes_registry_schema():
    registry, _ = _registry()
    server = NanoMcpServer(registry=registry)
    tools = server.handle_request({"id": 1, "method": "tools/list", "params": {}})["result"]["tools"]
    names = [tool["name"] for tool in tools]
    assert "nano_test" in names
    assert any(tool["name"] == "nano_test" and tool["inputSchema"] for tool in tools)


def test_call_tool_executes_allowed_tool():
    registry, calls = _registry()
    server = NanoMcpServer(registry=registry)
    result = server.handle_request(
        {"id": 2, "method": "tools/call", "params": {"name": "nano_test", "arguments": {"value": "x"}}}
    )["result"]
    assert result["isError"] is False
    assert "ok:x" in result["content"][0]["text"]
    assert calls == ["x"]


def test_call_tool_denied_when_approval_fails():
    registry, calls = _registry()
    server = NanoMcpServer(
        registry=registry,
        approval_callback=lambda name, args: False,
        approval_required=lambda name, args: True,
    )
    result = server.handle_request(
        {"id": 3, "method": "tools/call", "params": {"name": "nano_test", "arguments": {}}}
    )["result"]
    assert result["isError"] is True
    assert calls == []
