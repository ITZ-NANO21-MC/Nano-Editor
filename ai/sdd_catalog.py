"""Catálogo de skills, comandos y agentes de metodología SDD."""
from __future__ import annotations

import re
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple, Union

from ai.methodology_bundle import DEFAULT_BUNDLE_DIR, workspace_bundle_dir

_SECRET_RE = re.compile(r"(api[_ -]?key|token|secret|password|credential)", re.IGNORECASE)
_WORD_RE = re.compile(r"[A-Za-zÀ-ÿ0-9_-]+")
_MAX_SKILL_CHARS = 1200


@dataclass(frozen=True)
class CatalogItem:
    kind: str
    name: str
    description: str
    path: Path
    source: str
    auto: bool
    content: str


def _parse_frontmatter(text: str) -> Tuple[dict, str]:
    if not text.startswith("---"):
        return {}, text.strip()
    parts = text.split("---", 2)
    if len(parts) < 3:
        return {}, text.strip()
    metadata: dict = {}
    for line in parts[1].splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        metadata[key.strip().lower()] = value.strip().strip('"\'')
    return metadata, parts[2].strip()


def _read_item(path: Path, root: Path, source: str) -> Optional[CatalogItem]:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return None

    relative = path.relative_to(root)
    kind = relative.parts[0] if relative.parts else ""
    if kind not in ("skills", "commands", "agents"):
        return None

    metadata, content = _parse_frontmatter(text)
    fallback = path.parent.name if kind == "skills" else path.stem
    name = str(metadata.get("name") or fallback)
    description = str(metadata.get("description") or "")
    auto = str(metadata.get("auto", "false")).lower() in ("true", "1", "yes", "on")

    return CatalogItem(
        kind=kind,
        name=name,
        description=description,
        path=path,
        source=source,
        auto=auto,
        content=content,
    )


def _items_from(root: Path, source: str) -> List[CatalogItem]:
    if not root.exists():
        return []
    patterns = ("skills/*/SKILL.md", "commands/*.md", "agents/*.md")
    items: List[CatalogItem] = []
    for pattern in patterns:
        for path in sorted(root.glob(pattern)):
            item = _read_item(path, root, source)
            if item is not None:
                items.append(item)
    return items


def load_catalog(workspace_root: Union[str, Path]) -> List[CatalogItem]:
    merged: dict[Tuple[str, str], CatalogItem] = {}

    for item in _items_from(DEFAULT_BUNDLE_DIR, "default"):
        merged[(item.kind, item.name.lower())] = item

    workspace_root_path = Path(workspace_root) if workspace_root else Path()
    for item in _items_from(workspace_bundle_dir(workspace_root_path), "workspace"):
        merged[(item.kind, item.name.lower())] = item

    return sorted(merged.values(), key=lambda item: (item.kind, item.name.lower()))


def _redact(text: str) -> str:
    lines = []
    for line in text.splitlines():
        if _SECRET_RE.search(line):
            continue
        lines.append(line)
    return "\n".join(lines).strip()


def select_skills(
    catalog: List[CatalogItem],
    goal: str = "",
    limit: int = 2,
) -> List[CatalogItem]:
    candidates = [item for item in catalog if item.kind == "skills" and item.auto]
    if not candidates or limit <= 0:
        return []

    goal_words = set(word.lower() for word in _WORD_RE.findall(goal))

    def rank(item: CatalogItem):
        words = set(word.lower() for word in _WORD_RE.findall(f"{item.name} {item.description}"))
        return (-len(goal_words & words), item.name.lower())

    return sorted(candidates, key=rank)[:limit]


def build_methodology_context(
    workspace_root: Union[str, Path],
    goal: str = "",
    limit: int = 2,
) -> Tuple[str, List[CatalogItem]]:
    catalog = load_catalog(workspace_root)
    selected = select_skills(catalog, goal, limit)
    if not selected:
        return "", []

    commands = [item.name for item in catalog if item.kind == "commands"]
    agents = [item.name for item in catalog if item.kind == "agents"]
    blocks = [
        "# Metodología SDD del proyecto",
        f"Comandos disponibles: {', '.join(commands) if commands else 'ninguno'}",
        f"Agentes disponibles: {', '.join(agents) if agents else 'ninguno'}",
    ]
    for item in selected:
        content = _redact(item.content)[:_MAX_SKILL_CHARS]
        blocks.append(f"## Skill: {item.name}\n{content}")
    return "\n\n".join(blocks), selected


def _relative_item_path(item: CatalogItem, workspace_root=None) -> Path:
    roots = []
    if workspace_root:
        roots.append(workspace_bundle_dir(workspace_root))
    roots.append(DEFAULT_BUNDLE_DIR)
    for root in roots:
        try:
            return Path(item.path).relative_to(root)
        except (ValueError, TypeError):
            continue
    return Path(item.kind) / (
        f"{item.name}/SKILL.md" if item.kind == "skills" else f"{item.name}.md"
    )


def workspace_item_path(item: CatalogItem, workspace_root) -> Path:
    return workspace_bundle_dir(workspace_root) / _relative_item_path(item, workspace_root)


def ensure_workspace_copy(item: CatalogItem, workspace_root) -> Path:
    destination = workspace_item_path(item, workspace_root)
    if destination.exists():
        return destination
    relative = _relative_item_path(item, workspace_root)
    source = DEFAULT_BUNDLE_DIR / relative
    if not source.exists():
        source = Path(item.path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, destination)
    return destination


def _with_auto_flag(text: str, enabled: bool) -> str:
    value = "true" if enabled else "false"
    if not text.startswith("---"):
        return f"---\nauto: {value}\n---\n{text}"
    parts = text.split("---", 2)
    if len(parts) < 3:
        return f"---\nauto: {value}\n---\n{text}"
    lines = parts[1].splitlines()
    for index, line in enumerate(lines):
        if line.strip().lower().startswith("auto:"):
            lines[index] = f"auto: {value}"
            break
    else:
        lines.append(f"auto: {value}")
    return "---\n" + "\n".join(lines) + "\n---" + parts[2]


def set_item_auto(item: CatalogItem, workspace_root, enabled: bool) -> Path:
    target = ensure_workspace_copy(item, workspace_root)
    target.write_text(_with_auto_flag(target.read_text(encoding="utf-8"), enabled), encoding="utf-8")
    return target


def save_item_content(item: CatalogItem, workspace_root, content: str) -> Path:
    target = ensure_workspace_copy(item, workspace_root)
    target.write_text(content, encoding="utf-8")
    return target


def restore_item(item: CatalogItem, workspace_root) -> bool:
    relative = _relative_item_path(item, workspace_root)
    target = workspace_bundle_dir(workspace_root) / relative
    default = DEFAULT_BUNDLE_DIR / relative
    if not target.exists() or not default.exists():
        return False
    target.unlink()
    return True
