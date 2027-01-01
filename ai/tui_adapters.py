"""Registro extensible de adapters TUI para el panel IA (T-106).

Cada TUI declara sus capacidades y su `CliSpec` sin acoplar el panel a una
herramienta concreta. T-107 reutilizará este registro para la terminal PTY.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from ai.cli_contract import CliSpec


@dataclass(frozen=True)
class TuiCapabilities:
    """Capacidades observables de una TUI."""

    streams_events: bool = False
    supports_slash: bool = False
    supports_permissions: bool = False
    supports_pty: bool = False


@dataclass(frozen=True)
class TuiAdapter:
    """Contrato declarativo de una TUI integrable."""

    id: str
    name: str
    capabilities: TuiCapabilities = field(default_factory=TuiCapabilities)
    cli_spec: CliSpec | None = None
    is_stub: bool = False

    def supports(self, capability: str) -> bool:
        return bool(getattr(self.capabilities, capability, False))

    def session_key(self, workspace_root: str | None = None) -> str:
        """Clave de sesión aislada por adapter y workspace (nunca mezclar TUIs)."""
        root = str(workspace_root or "").strip()
        return f"{self.id}@{root}" if root else self.id


class TuiAdapterRegistry:
    """Registro por ID, extensible sin modificar el código del panel."""

    def __init__(self, builtins: bool = True) -> None:
        self._adapters: dict[str, TuiAdapter] = {}
        if builtins:
            for adapter in _BUILTIN_ADAPTERS:
                self.register(adapter)

    def register(self, adapter: TuiAdapter) -> TuiAdapter:
        key = str(adapter.id).strip().lower()
        if not key:
            raise ValueError("El adapter TUI necesita un ID")
        self._adapters[key] = adapter
        return adapter

    def get(self, adapter_id: str) -> TuiAdapter | None:
        return self._adapters.get(str(adapter_id or "").strip().lower())

    def ids(self) -> list[str]:
        return list(self._adapters)

    def all(self) -> list[TuiAdapter]:
        return list(self._adapters.values())


_BUILTIN_ADAPTERS = (
    TuiAdapter(
        id="opencode-acp",
        name="OpenCode ACP",
        capabilities=TuiCapabilities(
            streams_events=True,
            supports_slash=True,
            supports_permissions=True,
            supports_pty=True,
        ),
        cli_spec=CliSpec(
            name="opencode-acp",
            command=["opencode", "acp"],
            prompt_mode="acp",
            output_format="jsonrpc",
        ),
    ),
    TuiAdapter(
        id="opencode-cli",
        name="OpenCode CLI",
        capabilities=TuiCapabilities(
            streams_events=False,
            supports_slash=True,
            supports_permissions=False,
            supports_pty=True,
        ),
        cli_spec=CliSpec(
            name="opencode-cli",
            command=["opencode", "run"],
            prompt_mode="arg",
            output_format="json",
        ),
    ),
    TuiAdapter(
        id="agy",
        name="Agy (stub)",
        capabilities=TuiCapabilities(
            streams_events=False,
            supports_slash=True,
            supports_permissions=False,
            supports_pty=True,
        ),
        cli_spec=CliSpec(
            name="agy",
            command=["agy"],
            prompt_mode="arg",
            output_format="text",
        ),
        is_stub=True,
    ),
)

tui_adapters = TuiAdapterRegistry()
