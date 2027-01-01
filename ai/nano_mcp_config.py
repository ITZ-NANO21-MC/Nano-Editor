"""Configuración para conectar el servidor MCP de NanoEditor a OpenCode (T-075)."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any

SERVER_NAME = "nanoeditor"
PROJECT_ROOT = Path(__file__).resolve().parents[1]


def nano_mcp_command() -> list[str]:
    """Comando local que arranca el servidor MCP de NanoEditor por stdio."""
    return [sys.executable or "python3", "-m", "ai.nano_mcp_server"]


def nano_mcp_environment(root: Path | None = None) -> dict[str, str]:
    """Asegura que el proceso MCP encuentre el paquete ``ai`` del repositorio."""
    base = str(Path(root) if root else PROJECT_ROOT)
    existing = os.environ.get("PYTHONPATH", "")
    return {"PYTHONPATH": os.pathsep.join([base, existing]) if existing else base}


def mcp_config_content(base: dict[str, Any] | None = None) -> dict[str, Any]:
    """Devuelve el JSON de OpenCode con ``mcp.servers.nanoeditor`` inyectado."""
    content: dict[str, Any] = dict(base or {})
    mcp = dict(content.get("mcp") or {})
    servers = dict(mcp.get("servers") or {})
    command = nano_mcp_command()
    servers[SERVER_NAME] = {
        "type": "local",
        "command": command,
        "environment": nano_mcp_environment(),
        "enabled": True,
    }
    mcp["servers"] = servers
    content["mcp"] = mcp
    return content


def acp_mcp_servers() -> list[dict[str, Any]]:
    """Entrada ``mcpServers`` para ``session/new`` del protocolo ACP."""
    command = nano_mcp_command()
    env = nano_mcp_environment()
    return [
        {
            "name": SERVER_NAME,
            "command": command[0],
            "args": command[1:],
            "env": [{"name": key, "value": value} for key, value in env.items()],
        }
    ]
