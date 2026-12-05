"""Tests del bundle de metodología SDD (T-060)."""
from ai.agent import AIAgent
from ai.methodology_bundle import (
    DEFAULT_BUNDLE_DIR,
    default_bundle_files,
    install_bundle,
    workspace_bundle_dir,
)


def test_default_bundle_contains_expected_files():
    names = {str(path) for path in default_bundle_files()}
    assert "skills/spec-driven-development/SKILL.md" in names
    assert "skills/workflow-enforcer/SKILL.md" in names
    assert "skills/test-master/SKILL.md" in names
    assert "skills/code-reviewer/SKILL.md" in names
    assert "commands/plan.md" in names
    assert "commands/status.md" in names
    assert "agents/sdd-agent.md" in names
    assert (DEFAULT_BUNDLE_DIR / "README.md").exists()


def test_install_bundle_copies_files(tmp_path):
    result = install_bundle(str(tmp_path))
    assert not result["errors"]
    assert len(result["copied"]) == len(default_bundle_files())

    target = workspace_bundle_dir(str(tmp_path)) / "skills" / "workflow-enforcer" / "SKILL.md"
    source = DEFAULT_BUNDLE_DIR / "skills" / "workflow-enforcer" / "SKILL.md"
    assert target.read_text(encoding="utf-8") == source.read_text(encoding="utf-8")


def test_install_bundle_preserves_user_edits(tmp_path):
    install_bundle(str(tmp_path))
    target = workspace_bundle_dir(str(tmp_path)) / "agents" / "sdd-agent.md"
    target.write_text("# Edición del usuario\n", encoding="utf-8")

    result = install_bundle(str(tmp_path))
    assert "agents/sdd-agent.md" in result["skipped"]
    assert target.read_text(encoding="utf-8") == "# Edición del usuario\n"

    result = install_bundle(str(tmp_path), overwrite=True)
    assert "agents/sdd-agent.md" in result["copied"]
    assert "Edición del usuario" not in target.read_text(encoding="utf-8")


def test_agent_installs_bundle_on_workspace_start(monkeypatch, tmp_path):
    agent = AIAgent()
    monkeypatch.setattr(agent, "_call_llm", lambda *args, **kwargs: None)

    agent.start_task("objetivo", workspace_root=str(tmp_path))

    target = workspace_bundle_dir(str(tmp_path)) / "skills" / "spec-driven-development" / "SKILL.md"
    assert target.exists()
