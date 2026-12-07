"""Cálculo del progreso visible del plan agéntico."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, List, Optional

STATUS_ICONS = {
    "completed": "✅",
    "in_progress": "🔄",
    "pending": "⏳",
}
STATUS_COLORS = {
    "completed": ("#107C10", "#6CC45E"),
    "in_progress": ("#007ACC", "#4A9EFF"),
    "pending": ("#888888", "#AAAAAA"),
}


@dataclass
class ProgressSnapshot:
    completed: int
    active: int
    total: int
    percent: float
    steps: List[dict]


def progress_snapshot(plan: Any) -> ProgressSnapshot:
    steps = []
    for step in getattr(plan, "steps", []) or []:
        steps.append(
            {
                "id": str(getattr(step, "id", "?")),
                "title": str(getattr(step, "title", "Unnamed Step")),
                "status": str(getattr(step, "status", "pending")),
                "method": str(getattr(step, "method", "")),
                "tools": list(getattr(step, "tools", []) or []),
            }
        )
    completed = sum(1 for step in steps if step["status"] == "completed")
    active = sum(1 for step in steps if step["status"] == "in_progress")
    total = len(steps)
    percent = completed / total if total else 0.0
    return ProgressSnapshot(
        completed=completed,
        active=active,
        total=total,
        percent=percent,
        steps=steps,
    )


def step_label(step: dict, active_id: Optional[str] = None) -> str:
    icon = STATUS_ICONS.get(step.get("status"), "⏳")
    marker = "▶ " if active_id and step.get("id") == active_id and step.get("status") == "in_progress" else ""
    return f"{marker}{icon} {step.get('id', '?')}. {step.get('title', 'Unnamed Step')}"


def step_color(step: dict):
    return STATUS_COLORS.get(step.get("status"), STATUS_COLORS["pending"])
