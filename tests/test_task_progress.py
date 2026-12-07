"""Tests del panel de progreso agéntico (T-044)."""
from types import SimpleNamespace

from ai.agent import AIAgent
from ai.task_plan import TaskPlan, TaskStep, load_plan, plan_path, save_plan
from ui.task_progress import progress_snapshot, step_color, step_label


def _plan():
    return TaskPlan(
        title="Tarea",
        steps=[
            TaskStep(id="1", title="Analizar", status="completed"),
            TaskStep(id="2", title="Implementar", status="in_progress"),
            TaskStep(id="3", title="Verificar", status="pending"),
            TaskStep(id="4", title="Reportar", status="pending"),
        ],
    )


def test_progress_snapshot_counts_steps():
    snapshot = progress_snapshot(_plan())
    assert snapshot.total == 4
    assert snapshot.completed == 1
    assert snapshot.active == 1
    assert snapshot.percent == 0.25


def test_step_label_marks_active_step():
    steps = progress_snapshot(_plan()).steps
    assert step_label(steps[1], "2").startswith("▶")
    assert step_label(steps[2], "2").startswith("⏳")
    assert step_color(steps[0])[0] == "#107C10"


def test_agent_completion_marks_plan_progress(monkeypatch, tmp_path):
    agent = AIAgent()
    response = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content="Hecho", tool_calls=None))]
    )
    monkeypatch.setattr(agent, "_call_llm", lambda *args, **kwargs: response)
    agent.start_task("resolver", workspace_root=str(tmp_path))

    snapshot = progress_snapshot(load_plan(plan_path(tmp_path)))
    assert snapshot.completed == 4
    assert snapshot.percent == 1.0
