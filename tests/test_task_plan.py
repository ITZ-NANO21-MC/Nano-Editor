"""Tests del plan de tareas visible del agente (T-062)."""
from ai.task_plan import (
    TaskPlan,
    TaskStep,
    append_activity,
    default_plan,
    ensure_plan,
    load_plan,
    mark_all_completed,
    plan_context,
    save_plan,
    set_step_status,
)


def test_default_plan_has_methods_tools_and_statuses():
    plan = default_plan("crear módulo", ["spec-driven-development"])
    text = plan.to_markdown()

    assert "- [-] **Step 1**: Analizar objetivo y contexto (in_progress)" in text
    assert "- [ ] **Step 2**: Implementar cambios (pending)" in text
    assert "Método:" in text
    assert "Herramientas:" in text
    assert "spec-driven-development" in text


def test_ensure_plan_is_idempotent_for_same_goal(tmp_path):
    first = ensure_plan(tmp_path, "crear módulo", ["spec-driven-development"])
    original = first.read_text(encoding="utf-8")

    second = ensure_plan(tmp_path, "crear módulo", ["spec-driven-development"])
    assert second == first
    assert second.read_text(encoding="utf-8") == original

    third = ensure_plan(tmp_path, "otro objetivo")
    assert third.read_text(encoding="utf-8") != original


def test_activity_and_status_updates(tmp_path):
    path = ensure_plan(tmp_path, "tarea")
    append_activity(path, "fs_write_file: ok")
    assert set_step_status(path, "2", "in_progress") is True
    assert set_step_status(path, "missing", "completed") is False

    plan = load_plan(path)
    assert plan is not None
    assert plan.steps[1].status == "in_progress"
    assert "fs_write_file: ok" in plan.activity


def test_mark_all_completed_and_context(tmp_path):
    path = ensure_plan(tmp_path, "tarea")
    assert mark_all_completed(path) is True

    context = plan_context(path)
    assert "Plan activo en .nano/agent_task.md" in context
    assert "- [x] **Step 1**" in context
    assert "- [x] **Step 4**" in context
    assert "Objetivo verificado" in context


def test_roundtrip_preserves_methods_and_tools(tmp_path):
    plan = TaskPlan(
        title="Tarea",
        description="Contexto",
        steps=[
            TaskStep(
                id="1",
                title="Analizar",
                status="in_progress",
                method="Leer contexto",
                tools=["list_dir", "fs_read_file"],
            )
        ],
        activity=["paso previo"],
    )
    path = save_plan(tmp_path / ".nano" / "agent_task.md", plan)
    restored = load_plan(path)

    assert restored is not None
    assert restored.title == "Tarea"
    assert restored.steps[0].method == "Leer contexto"
    assert restored.steps[0].tools == ["list_dir", "fs_read_file"]
    assert restored.activity == ["paso previo"]
