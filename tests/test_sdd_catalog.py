"""Tests del catálogo SDD y su inyección en el agente (T-061)."""
from types import SimpleNamespace

from ai.agent import AIAgent
from ai.sdd_catalog import (
    build_methodology_context,
    load_catalog,
    restore_item,
    save_item_content,
    select_skills,
    set_item_auto,
)


def _workspace_skill(tmp_path, name, content, auto="true"):
    folder = tmp_path / ".nano" / "opencode" / "skills" / name
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "SKILL.md").write_text(content, encoding="utf-8")


def test_default_catalog_contains_bundle_kinds(tmp_path):
    catalog = load_catalog(tmp_path)
    kinds = {item.kind for item in catalog}
    assert {"skills", "commands", "agents"} <= kinds
    assert any(item.name == "spec-driven-development" for item in catalog)
    assert any(item.name == "plan" and item.kind == "commands" for item in catalog)
    assert any(item.name == "sdd-agent" and item.kind == "agents" for item in catalog)


def test_default_catalog_includes_express_methodology(tmp_path):
    catalog = load_catalog(tmp_path)
    names = {(item.kind, item.name) for item in catalog}
    for name in (
        "spec-driven-development", "workflow-enforcer", "task-coordinator",
        "security-check", "project-initializer", "test-master",
        "code-reviewer", "security-reviewer", "security-auditor",
    ):
        assert ("skills", name) in names
    for name in ("verify", "deliver", "flujo", "manual"):
        assert ("commands", name) in names
    assert ("agents", "delivery-guard") in names
    selected = select_skills(catalog, "planificar tests", limit=2)
    assert {item.name for item in selected} <= {
        "spec-driven-development", "workflow-enforcer"
    }


def test_workspace_override_wins(tmp_path):
    _workspace_skill(
        tmp_path,
        "workflow-enforcer",
        "---\nname: workflow-enforcer\ndescription: Override local\nauto: true\n---\nContenido local",
    )

    catalog = load_catalog(tmp_path)
    matches = [item for item in catalog if item.name == "workflow-enforcer"]
    assert len(matches) == 1
    assert matches[0].source == "workspace"
    assert "Contenido local" in matches[0].content


def test_select_skills_respects_auto_and_limit(tmp_path):
    catalog = load_catalog(tmp_path)
    selected = select_skills(catalog, "planificar tests", limit=2)
    assert len(selected) == 2
    assert all(item.kind == "skills" and item.auto for item in selected)
    assert {item.name for item in selected} <= {"spec-driven-development", "workflow-enforcer"}


def test_methodology_context_redacts_secrets(tmp_path):
    _workspace_skill(
        tmp_path,
        "workflow-enforcer",
        "---\nname: workflow-enforcer\ndescription: Checklist y flujo SDD\nauto: true\n---\n"
        "API_KEY=SUPERSECRET123\nMantén el checklist actualizado",
    )

    context, selected = build_methodology_context(tmp_path, "checklist", limit=1)
    assert "Metodología SDD" in context
    assert "workflow-enforcer" in context
    assert "SUPERSECRET123" not in context
    assert len(selected) == 1


def test_agent_injects_methodology_and_notifies(monkeypatch, tmp_path):
    agent = AIAgent()
    captured = []

    def fake_llm(messages, tools=None):
        captured.append(messages)
        message = SimpleNamespace(content="Hecho", tool_calls=None)
        return SimpleNamespace(choices=[SimpleNamespace(message=message)])

    monkeypatch.setattr(agent, "_call_llm", fake_llm)
    events = []
    result = agent.start_task(
        "crear un módulo",
        workspace_root=str(tmp_path),
        callback=lambda event, message: events.append((event, message)),
    )

    assert result == "Hecho"
    assert captured
    assert "Metodología SDD" in captured[0][0]["content"]
    assert any(event == "system" and "Skills aplicadas" in message for event, message in events)


def test_set_auto_and_restore_workspace_override(tmp_path):
    item = next(
        item for item in load_catalog(tmp_path)
        if item.name == "spec-driven-development" and item.kind == "skills"
    )
    target = set_item_auto(item, tmp_path, False)

    reloaded = next(
        candidate for candidate in load_catalog(tmp_path)
        if candidate.name == "spec-driven-development" and candidate.kind == "skills"
    )
    assert reloaded.source == "workspace"
    assert reloaded.auto is False
    assert "Spec-Driven Development" in target.read_text(encoding="utf-8")

    assert restore_item(reloaded, tmp_path) is True
    restored = next(
        candidate for candidate in load_catalog(tmp_path)
        if candidate.name == "spec-driven-development" and candidate.kind == "skills"
    )
    assert restored.source == "default"
    assert restored.auto is True


def test_save_item_content_creates_workspace_override(tmp_path):
    item = next(
        item for item in load_catalog(tmp_path)
        if item.name == "plan" and item.kind == "commands"
    )
    target = save_item_content(item, tmp_path, "---\nname: plan\n---\nContenido local")

    reloaded = next(candidate for candidate in load_catalog(tmp_path) if candidate.name == "plan")
    assert reloaded.source == "workspace"
    assert reloaded.content == "Contenido local"
    assert "Contenido local" in target.read_text(encoding="utf-8")
