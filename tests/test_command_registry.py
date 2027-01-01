"""Tests del registro de slash commands y expansión de argumentos (T-106)."""
from __future__ import annotations

from core.command_registry import CommandRegistry


def _md(description: str, body: str) -> str:
    return f"---\ndescription: {description}\n---\n{body}\n"


def test_loads_project_and_global_commands_with_description(tmp_path):
    home = tmp_path / "home"
    project = tmp_path / "project"
    (home / ".config" / "opencode" / "commands").mkdir(parents=True)
    (project / ".opencode" / "commands").mkdir(parents=True)

    (home / ".config" / "opencode" / "commands" / "verify.md").write_text(
        _md("Verificar el diff", "Revisa /verify con $ARGUMENTS"), encoding="utf-8"
    )
    (project / ".opencode" / "commands" / "flujo.md").write_text(
        _md("Ejecutar flujo", "Corre $1 sobre $2"), encoding="utf-8"
    )

    registry = CommandRegistry(workspace_root=project, home_dir=home)
    assert set(registry.names()) == {"verify", "flujo"}
    assert registry.get("verify").description == "Verificar el diff"
    assert registry.get("flujo").source == "project"
    assert registry.get("verify").source == "global"


def test_precedence_project_over_global_over_acp(tmp_path):
    home = tmp_path / "home"
    project = tmp_path / "project"
    (home / ".config" / "opencode" / "commands").mkdir(parents=True)
    (project / ".opencode" / "commands").mkdir(parents=True)

    (home / ".config" / "opencode" / "commands" / "verify.md").write_text(
        _md("Global", "global $ARGUMENTS"), encoding="utf-8"
    )
    (project / ".opencode" / "commands" / "verify.md").write_text(
        _md("Proyecto", "proyecto $ARGUMENTS"), encoding="utf-8"
    )

    registry = CommandRegistry(workspace_root=project, home_dir=home)
    registry.register_acp_commands(["verify", "deliver"])
    assert registry.get("verify").source == "project"
    assert registry.get("deliver").source == "acp"
    assert registry.expand("verify", "T-106") == "proyecto T-106"


def test_expands_arguments_and_positional_tokens(tmp_path):
    project = tmp_path / "project"
    (project / ".opencode" / "commands").mkdir(parents=True)
    (project / ".opencode" / "commands" / "revisar.md").write_text(
        _md("Revisar archivos", "Revisa $1 y $2: $ARGUMENTS"), encoding="utf-8"
    )
    registry = CommandRegistry(workspace_root=project, home_dir=tmp_path / "home")

    assert registry.expand("revisar", "a.py b.py extra") == "Revisa a.py y b.py: a.py b.py extra"
    assert registry.expand("revisar", "a.py") == "Revisa a.py y : a.py"
    registry.register_acp_commands(["flujo"])
    assert registry.expand("flujo", "T-106") == "/flujo T-106"


def test_complete_filters_and_returns_sorted_names(tmp_path):
    project = tmp_path / "project"
    (project / ".opencode" / "commands").mkdir(parents=True)
    for name in ("verify", "ver", "deliver"):
        (project / ".opencode" / "commands" / f"{name}.md").write_text(
            _md(f"Comando {name}", f"Texto {name}"), encoding="utf-8"
        )
    registry = CommandRegistry(workspace_root=project, home_dir=tmp_path / "home")
    assert registry.complete("/ver") == ["ver", "verify"]
    assert registry.complete("/de") == ["deliver"]
    assert registry.complete("/zzz") == []
