"""Servidor MCP local que expone las tools de NanoEditor a OpenCode."""
from __future__ import annotations

import json
import os
import sys
from typing import Callable, Optional

from ai.security import AISecurityManager
from ai.tools import ToolRegistry
from event_bus import Events, event_bus
from logger import logger


class NanoMcpServer:
    """Manejador de requests MCP (stdio) sobre ``ToolRegistry``."""

    def __init__(
        self,
        workspace_root: str = "",
        registry: Optional[ToolRegistry] = None,
        security=None,
        approval_callback: Optional[Callable[[str, dict], bool]] = None,
        approval_required: Optional[Callable[[str, dict], bool]] = None,
    ) -> None:
        self.registry = registry or ToolRegistry(subscribe_to_events=False)
        self.registry.set_workspace_root(workspace_root or os.getcwd())
        self.security = security or AISecurityManager()
        self.approval_callback = approval_callback
        self.approval_required = approval_required

    def handle_request(self, request: dict) -> dict:
        """Resolver un request JSON-RPC sin depender del transporte."""
        request_id = request.get("id")
        method = str(request.get("method") or "")
        params = request.get("params") or {}
        try:
            if method == "tools/list":
                result = {"tools": self.registry.list_tools()}
            elif method == "tools/call":
                result = self._call_tool(params)
            else:
                raise ValueError(f"método MCP desconocido: {method}")
            return {"jsonrpc": "2.0", "id": request_id, "result": result}
        except Exception as error:
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "error": {"code": -32603, "message": str(error)},
            }

    def _call_tool(self, params: dict) -> dict:
        name = str(params.get("name") or "")
        arguments = params.get("arguments") or {}
        if not isinstance(arguments, dict):
            raise ValueError("arguments debe ser un objeto")
        if name not in self.registry._tools:
            raise ValueError(f"tool desconocida: {name}")

        needs_approval = (
            self.approval_required(name, arguments)
            if self.approval_required
            else self.security.requires_approval(name, arguments)
        )
        event_bus.emit(Events.MCP_TOOL_REQUEST, {"name": name, "arguments": arguments})
        if needs_approval:
            approved = self.approval_callback(name, arguments) if self.approval_callback else False
            if not approved:
                return {
                    "content": [{"type": "text", "text": "Tool execution denied by user."}],
                    "isError": True,
                }
        result = self.registry.execute_tool(name, arguments)
        return {"content": [{"type": "text", "text": str(result)}], "isError": False}

    def serve(self, stream_in=None, stream_out=None) -> None:
        """Bucle stdio JSON-RPC (una línea por request)."""
        incoming = stream_in or sys.stdin
        outgoing = stream_out or sys.stdout
        for line in incoming:
            line = line.strip()
            if not line:
                continue
            try:
                request = json.loads(line)
                response = self.handle_request(request)
            except json.JSONDecodeError as error:
                response = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": str(error)}}
            outgoing.write(json.dumps(response, ensure_ascii=False) + "\n")
            outgoing.flush()


def main() -> None:
    NanoMcpServer(workspace_root=os.getcwd()).serve()


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        logger.error(f"Servidor MCP de NanoEditor terminado: {error}")
