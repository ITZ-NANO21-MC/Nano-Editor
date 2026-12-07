"""Descubrimiento y lectura de artefactos generados por el agente."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

ARTIFACT_NAMES = ("implementation_plan.md", "walkthrough.md")
MAX_ARTIFACT_CHARS = 20000


@dataclass
class Artifact:
    name: str
    path: Path
    text: str
    summary: str
    modified: str


def artifact_candidates(workspace_root, name: str) -> List[Path]:
    root = Path(workspace_root)
    return [
        root / ".nano" / "artifacts" / name,
        root / ".nano" / name,
        root / name,
    ]


def discover_artifacts(workspace_root) -> Dict[str, Path]:
    found: Dict[str, Path] = {}
    for name in ARTIFACT_NAMES:
        for candidate in artifact_candidates(workspace_root, name):
            if candidate.is_file():
                found[name] = candidate
                break
    return found


def artifact_summary(text: str) -> str:
    lines = [line.strip() for line in text.splitlines()]
    for line in lines:
        if line and not line.startswith("#"):
            return line[:120]
    for line in lines:
        if line.startswith("#"):
            return line.lstrip("# ").strip()[:120]
    return "(sin contenido)"


def load_artifacts(workspace_root) -> List[Artifact]:
    artifacts: List[Artifact] = []
    for name, path in discover_artifacts(workspace_root).items():
        try:
            raw = path.read_text(encoding="utf-8", errors="replace")
            timestamp = datetime.fromtimestamp(path.stat().st_mtime).strftime("%Y-%m-%d %H:%M")
        except OSError:
            continue
        text = raw[:MAX_ARTIFACT_CHARS]
        artifacts.append(
            Artifact(
                name=name,
                path=path,
                text=text,
                summary=artifact_summary(text),
                modified=timestamp,
            )
        )
    return artifacts


def find_artifact(workspace_root, name: str) -> Optional[Path]:
    return discover_artifacts(workspace_root).get(name)
