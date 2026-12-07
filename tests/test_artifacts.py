"""Tests del visor de artefactos (T-045)."""
import os

import pytest

from ai.artifacts import artifact_summary, load_artifacts
from ai.tools import ToolRegistry
from event_bus import Events, event_bus


def test_load_artifacts_prefers_nano_artifacts_dir(tmp_path):
    artifacts_dir = tmp_path / ".nano" / "artifacts"
    artifacts_dir.mkdir(parents=True)
    (artifacts_dir / "implementation_plan.md").write_text(
        "# Plan\n\nPlan breve\nMás detalle", encoding="utf-8"
    )
    (tmp_path / ".nano" / "walkthrough.md").write_text(
        "# Walkthrough\n\nGuía breve", encoding="utf-8"
    )
    (tmp_path / "implementation_plan.md").write_text("# Viejo\n\nRoot", encoding="utf-8")

    items = load_artifacts(tmp_path)
    by_name = {item.name: item for item in items}

    assert set(by_name) == {"implementation_plan.md", "walkthrough.md"}
    assert by_name["implementation_plan.md"].path.parent == artifacts_dir
    assert by_name["implementation_plan.md"].summary == "Plan breve"
    assert by_name["walkthrough.md"].summary == "Guía breve"


def test_load_artifacts_handles_missing_workspace(tmp_path):
    assert load_artifacts(tmp_path) == []
    assert artifact_summary("# Sólo título") == "Sólo título"


def test_fs_write_file_emits_artifact_event(monkeypatch, tmp_path):
    registry = ToolRegistry(subscribe_to_events=False)
    registry.set_workspace_root(str(tmp_path))
    seen = []

    def listener(path):
        seen.append(path)

    event_bus.subscribe(Events.ARTIFACT_READY, listener)
    try:
        registry.fs_write_file(
            str(tmp_path / ".nano" / "artifacts" / "walkthrough.md"),
            "# Walkthrough",
        )
        registry.fs_write_file(str(tmp_path / "otro.md"), "texto")
    finally:
        event_bus.unsubscribe(Events.ARTIFACT_READY, listener)

    assert len(seen) == 1
    assert os.path.basename(seen[0]) == "walkthrough.md"
    assert load_artifacts(tmp_path)[0].name == "walkthrough.md"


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


def test_artifact_viewer_lists_and_previews(ctk_root, tmp_path):
    from ui.artifact_viewer import ArtifactViewer

    artifacts_dir = tmp_path / ".nano" / "artifacts"
    artifacts_dir.mkdir(parents=True)
    (artifacts_dir / "implementation_plan.md").write_text("# Plan\n\nContenido del plan", encoding="utf-8")
    (artifacts_dir / "walkthrough.md").write_text("# Guía\n\nContenido de la guía", encoding="utf-8")

    viewer = ArtifactViewer(ctk_root, tmp_path)
    ctk_root.update()
    try:
        assert len(viewer.tree.get_children("")) == 2
        assert "Contenido del plan" in viewer.preview.get("1.0", "end")
        assert "2 artefactos" in viewer.status.cget("text")
    finally:
        viewer.destroy()
        ctk_root.update()
