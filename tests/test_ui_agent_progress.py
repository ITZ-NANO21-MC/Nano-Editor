"""Tests de UI del panel de progreso agéntico (T-044)."""
import os

import pytest

pytestmark = pytest.mark.skipif(
    not os.environ.get("DISPLAY"),
    reason="Requiere un display X11 (variable DISPLAY)",
)


@pytest.fixture(scope="module")
def ctk_root():
    import customtkinter as ctk

    root = ctk.CTk()
    root.geometry("900x600")
    root.update()
    yield root
    try:
        root.destroy()
    except Exception:
        pass


@pytest.fixture
def panel(ctk_root):
    from ui.agent_panel import AgentPanel

    instance = AgentPanel(ctk_root)
    ctk_root.update()
    yield instance, ctk_root
    try:
        instance.destroy()
        ctk_root.update()
    except Exception:
        pass


def test_panel_refreshes_progress_from_plan(panel, tmp_path):
    from ai.task_plan import TaskPlan, TaskStep, plan_path, save_plan

    instance, root = panel
    path = save_plan(
        plan_path(tmp_path),
        TaskPlan(
            title="Tarea",
            steps=[
                TaskStep(id="1", title="Analizar", status="completed"),
                TaskStep(id="2", title="Implementar", status="in_progress"),
                TaskStep(id="3", title="Verificar", status="pending"),
                TaskStep(id="4", title="Reportar", status="pending"),
            ],
        ),
    )
    instance.plan_path = str(path)
    instance.current_step = "2"
    instance._refresh_progress()
    root.update()

    text = instance.progress_label.cget("text")
    labels = [child.cget("text") for child in instance.progress_steps.winfo_children()]
    assert "1/4" in text
    assert "25%" in text
    assert any(label.startswith("▶") for label in labels)


def test_panel_marks_step_boundaries(panel):
    instance, root = panel
    instance._add_step_boundary("3")
    root.update()
    texts = [
        child.cget("text")
        for frame in instance.trace_view.winfo_children()
        for child in frame.winfo_children()
    ]
    assert any("STEP 3" in text for text in texts)
