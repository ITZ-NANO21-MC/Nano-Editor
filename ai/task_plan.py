"""Plan de tareas visible del agente en `.nano/agent_task.md`."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional, Sequence

STATUS_MARKS = {"pending": "[ ]", "in_progress": "[-]", "completed": "[x]"}
STATUS_NAMES = {value: key for key, value in STATUS_MARKS.items()}
_STEP_RE = re.compile(r"^- \[([ x-])\] \*\*Step ([^*]+)\*\*: (.*?) \(([a-z_]+)\)\s*$")
_ACTIVITY_HEADER = "## Actividad del agente"


@dataclass
class TaskStep:
    id: str
    title: str
    status: str = "pending"
    method: str = ""
    tools: List[str] = field(default_factory=list)

    @staticmethod
    def from_dict(data: dict) -> "TaskStep":
        status = str(data.get("status", "pending"))
        if status not in STATUS_MARKS:
            status = "pending"
        raw_tools = data.get("tools", [])
        if isinstance(raw_tools, str):
            tools = [tool.strip() for tool in raw_tools.split(",") if tool.strip()]
        elif isinstance(raw_tools, (list, tuple)):
            tools = [str(tool) for tool in raw_tools]
        else:
            tools = []
        return TaskStep(
            id=str(data.get("id", "?")),
            title=str(data.get("title", "Unnamed Step")),
            status=status,
            method=str(data.get("method", "")),
            tools=tools,
        )


@dataclass
class TaskPlan:
    title: str
    description: str = ""
    steps: List[TaskStep] = field(default_factory=list)
    activity: List[str] = field(default_factory=list)

    def to_markdown(self) -> str:
        lines = [
            f"# 📋 Agent Task Plan: {self.title}",
            "",
            f"**Context**: {self.description}",
            "",
            "## Pasos",
        ]
        for step in self.steps:
            mark = STATUS_MARKS.get(step.status, "[ ]")
            lines.append(f"- {mark} **Step {step.id}**: {step.title} ({step.status})")
            if step.method:
                lines.append(f"  - Método: {step.method}")
            if step.tools:
                lines.append(f"  - Herramientas: {', '.join(step.tools)}")
        lines.extend(["", _ACTIVITY_HEADER, ""])
        if self.activity:
            lines.extend(f"- {item}" for item in self.activity[-20:])
        else:
            lines.append("- (sin actividad registrada)")
        return "\n".join(lines) + "\n"

    @staticmethod
    def from_markdown(text: str) -> "TaskPlan":
        title = "Agent Task"
        description = ""
        steps: List[TaskStep] = []
        activity: List[str] = []
        in_activity = False
        last_step: Optional[TaskStep] = None

        for line in text.splitlines():
            if line.startswith("# 📋 Agent Task Plan:"):
                title = line.split(":", 1)[1].strip()
                continue
            if line.startswith("**Context**:"):
                description = line.split(":", 1)[1].strip()
                continue
            if line.strip() == _ACTIVITY_HEADER:
                in_activity = True
                continue
            if in_activity:
                if line.startswith("- "):
                    item = line[2:].strip()
                    if item and item != "(sin actividad registrada)":
                        activity.append(item)
                continue

            match = _STEP_RE.match(line)
            if match:
                mark, step_id, step_title, status = match.groups()
                resolved_status = STATUS_NAMES.get(mark, "pending")
                if status in STATUS_MARKS:
                    resolved_status = status
                last_step = TaskStep(
                    id=step_id.strip(),
                    title=step_title.strip(),
                    status=resolved_status,
                )
                steps.append(last_step)
                continue

            stripped = line.strip()
            if last_step is not None and stripped.startswith("- Método:"):
                last_step.method = stripped.split(":", 1)[1].strip()
                continue
            if last_step is not None and stripped.startswith("- Herramientas:"):
                raw_tools = stripped.split(":", 1)[1].strip()
                last_step.tools = [tool.strip() for tool in raw_tools.split(",") if tool.strip()]

        return TaskPlan(title=title, description=description, steps=steps, activity=activity)


def plan_path(workspace_root) -> Path:
    return Path(workspace_root) / ".nano" / "agent_task.md"


def default_plan(goal: str, skills: Sequence[str] | None = None) -> TaskPlan:
    skill_note = ""
    if skills:
        skill_note = " Skills aplicadas: " + ", ".join(skills)
    return TaskPlan(
        title=goal[:80],
        description=f"Objetivo del usuario: {goal}.{skill_note}",
        steps=[
            TaskStep(
                id="1",
                title="Analizar objetivo y contexto",
                status="in_progress",
                method="Leer el contexto SDD y explorar el workspace con herramientas de sólo lectura",
                tools=["list_dir", "fs_read_file", "grep_search"],
            ),
            TaskStep(
                id="2",
                title="Implementar cambios",
                method="Aplicar cambios mínimos y pedir aprobación para herramientas inseguras",
                tools=["fs_create_file", "fs_write_file", "replace_file_content"],
            ),
            TaskStep(
                id="3",
                title="Verificar con tests",
                method="Ejecutar la suite y revisar el diff antes de cerrar la tarea",
                tools=["terminal_run"],
            ),
            TaskStep(
                id="4",
                title="Reportar resultado",
                method="Marcar el plan como completado y resumir lo realizado",
            ),
        ],
    )


def save_plan(path: Path, plan: TaskPlan) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(plan.to_markdown(), encoding="utf-8")
    return target


def load_plan(path: Path) -> Optional[TaskPlan]:
    target = Path(path)
    if not target.exists():
        return None
    try:
        return TaskPlan.from_markdown(target.read_text(encoding="utf-8"))
    except OSError:
        return None


def ensure_plan(
    workspace_root,
    goal: str,
    skills: Sequence[str] | None = None,
) -> Path:
    target = plan_path(workspace_root)
    existing = load_plan(target)
    if existing is not None and existing.title == goal[:80] and existing.steps:
        return target
    return save_plan(target, default_plan(goal, skills))


def append_activity(path: Path, message: str) -> None:
    target = Path(path)
    plan = load_plan(target) or TaskPlan(title="Agent Task")
    plan.activity.append(message[:300])
    save_plan(target, plan)


def set_step_status(path: Path, step_id: str, status: str) -> bool:
    if status not in STATUS_MARKS:
        return False
    target = Path(path)
    plan = load_plan(target)
    if plan is None:
        return False
    for step in plan.steps:
        if step.id == step_id:
            step.status = status
            save_plan(target, plan)
            return True
    return False


def mark_all_completed(path: Path) -> bool:
    target = Path(path)
    plan = load_plan(target)
    if plan is None:
        return False
    for step in plan.steps:
        step.status = "completed"
    plan.activity.append("Objetivo verificado; plan completado")
    save_plan(target, plan)
    return True


def plan_context(path: Path, limit: int = 5) -> str:
    plan = load_plan(path)
    if plan is None:
        return ""
    snapshot = TaskPlan(
        title=plan.title,
        description=plan.description,
        steps=plan.steps,
        activity=plan.activity[-limit:],
    )
    return f"Plan activo en .nano/agent_task.md:\n{snapshot.to_markdown()}"
