"""Tests del registro extensible de adapters TUI (T-106)."""
from __future__ import annotations

from ai.cli_contract import CliSpec
from ai.tui_adapters import TuiAdapter, TuiAdapterRegistry, TuiCapabilities, tui_adapters


def test_builtin_adapters_are_registered():
    assert set(tui_adapters.ids()) >= {"opencode-acp", "opencode-cli", "agy"}

    acp = tui_adapters.get("opencode-acp")
    assert acp.name == "OpenCode ACP"
    assert acp.capabilities.streams_events is True
    assert acp.capabilities.supports_slash is True
    assert acp.capabilities.supports_permissions is True

    cli = tui_adapters.get("opencode-cli")
    assert cli.capabilities.streams_events is False
    assert cli.capabilities.supports_permissions is False
    assert isinstance(cli.cli_spec, CliSpec)

    agy = tui_adapters.get("agy")
    assert agy.is_stub is True
    assert agy.capabilities.supports_slash is True


def test_registry_allows_custom_adapter_without_modifying_builtins():
    registry = TuiAdapterRegistry(builtins=False)
    custom = TuiAdapter(
        id="mi-tui",
        name="Mi TUI",
        capabilities=TuiCapabilities(streams_events=True, supports_pty=True),
        cli_spec=CliSpec("mi-tui", ["mi-tui", "acp"]),
    )
    registry.register(custom)
    assert registry.get("mi-tui") is custom
    assert registry.get("desconocida") is None
    assert custom.supports("streams_events") is True
    assert custom.supports("supports_permissions") is False


def test_each_adapter_has_isolated_session_key():
    acp = tui_adapters.get("opencode-acp")
    cli = tui_adapters.get("opencode-cli")
    assert acp.session_key("/repo") != cli.session_key("/repo")
    assert acp.session_key("/repo") == acp.session_key("/repo")
    assert acp.session_key("/repo") != acp.session_key("/otro")
