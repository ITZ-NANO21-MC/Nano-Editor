"""Tests del dispatcher genérico de comandos SDD."""
from ai.command_dispatcher import discover_commands, resolve_command


def _write_command(directory, name, body, description="desc", agent=None, model=None):
    directory.mkdir(parents=True, exist_ok=True)
    frontmatter = f"---\nname: {name}\ndescription: {description}\n"
    if agent:
        frontmatter += f"agent: {agent}\n"
    if model:
        frontmatter += f"model: {model}\n"
    frontmatter += "---\n"
    (directory / f"{name}.md").write_text(frontmatter + body, encoding="utf-8")


def test_discovers_workspace_and_user_commands(tmp_path, monkeypatch):
    _write_command(tmp_path / ".opencode" / "commands", "copied", "copiado")
    _write_command(tmp_path / ".nano" / "commands", "custom", "personalizado")
    monkeypatch.delenv("OPENCODE_COMMANDS_PATH", raising=False)
    names = [spec.name for spec in discover_commands(str(tmp_path))]
    assert "copied" in names and "custom" in names


def test_resolves_arguments_and_metadata(tmp_path, monkeypatch):
    _write_command(
        tmp_path / ".nano" / "commands", "status",
        "Uso: $ARGUMENTS", description="Estado", agent="sdd-agent",
        model="opencode/hy4-flash-free",
    )
    monkeypatch.delenv("OPENCODE_COMMANDS_PATH", raising=False)
    result = resolve_command("/status T-064 completed", str(tmp_path))
    assert result is not None
    assert result.prompt == "Uso: T-064 completed"
    assert result.agent == "sdd-agent"
    assert result.model == "opencode/hy4-flash-free"


def test_workspace_override_wins(tmp_path, monkeypatch):
    _write_command(tmp_path / ".opencode" / "commands", "plan", "global")
    _write_command(tmp_path / ".nano" / "commands", "plan", "workspace")
    monkeypatch.delenv("OPENCODE_COMMANDS_PATH", raising=False)
    result = resolve_command("/plan", str(tmp_path))
    assert result is not None and result.prompt == "workspace"


def test_agent_applies_command_before_prompt(tmp_path, monkeypatch):
    from ai.agent import _apply_command

    _write_command(tmp_path / ".nano" / "commands", "plan", "plan para $ARGUMENTS")
    monkeypatch.delenv("OPENCODE_COMMANDS_PATH", raising=False)
    prompt, model = _apply_command("/plan T-074", str(tmp_path))
    assert prompt == "plan para T-074"
    assert model == ""


def test_unknown_command_returns_none(tmp_path, monkeypatch):
    monkeypatch.delenv("OPENCODE_COMMANDS_PATH", raising=False)
    assert resolve_command("/missing", str(tmp_path)) is None
