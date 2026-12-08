"""Catálogo de skills/comandos/agentes de OpenCode y selección manual."""
from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Union

from ai.methodology_bundle import DEFAULT_BUNDLE_DIR
from event_bus import Events, event_bus

_NAME_RE = re.compile(r"^[A-Za-z0-9_-]{1,80}$")
_WORD_RE = re.compile(r"[A-Za-zÀ-ÿ0-9_-]+")
_PATTERNS = (
    "skills/*/SKILL.md",
    "commands/*.md",
    "commands/*/*.md",
    "agent/*.md",
    "agents/*.md",
)
_KINDS = ("skills", "commands", "agents")


@dataclass(frozen=True)
class OpenCodeItem:
    kind: str
    name: str
    description: str
    path: Path
    source: str
    auto: bool = False


def global_catalog_root() -> Path:
    return Path(os.path.expanduser("~")) / ".config" / "opencode"


def _parse_frontmatter(text: str) -> tuple[dict, str]:
    if not text.startswith("---"):
        return {}, text.strip()
    parts = text.split("---", 2)
    if len(parts) < 3:
        return {}, text.strip()
    metadata = {}
    for line in parts[1].splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        metadata[key.strip().lower()] = value.strip().strip("\"'")
    return metadata, parts[2].strip()


def _safe_name(value: object, fallback: str) -> str:
    name = str(value or "").strip()
    return name if _NAME_RE.fullmatch(name) else fallback


def _read_item(path: Path, root: Path, source: str):
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    try:
        relative = path.relative_to(root)
    except ValueError:
        return None
    folder = relative.parts[0] if relative.parts else ""
    kind = "agents" if folder == "agent" else folder
    if kind not in _KINDS:
        return None
    metadata, _body = _parse_frontmatter(text)
    fallback = path.parent.name if kind == "skills" else path.stem
    name = _safe_name(metadata.get("name"), fallback)
    description = str(metadata.get("description", ""))[:200]
    auto = str(metadata.get("auto", "false")).lower() in ("true", "1", "yes", "on")
    return OpenCodeItem(kind, name, description, path, source, auto)


def _items_from(root: Path, source: str) -> List[OpenCodeItem]:
    if not root.exists():
        return []
    items = []
    for pattern in _PATTERNS:
        for path in sorted(root.glob(pattern)):
            item = _read_item(path, root, source)
            if item is not None:
                items.append(item)
    return items


def load_catalog(workspace_root: Union[str, Path] = "") -> List[OpenCodeItem]:
    merged: Dict[tuple[str, str], OpenCodeItem] = {}
    for item in _items_from(global_catalog_root(), "global"):
        merged[(item.kind, item.name.lower())] = item
    for item in _items_from(DEFAULT_BUNDLE_DIR, "bundle"):
        merged[(item.kind, item.name.lower())] = item
    if workspace_root:
        workspace_bundle = Path(workspace_root) / ".opencode"
        for item in _items_from(workspace_bundle, "workspace"):
            merged[(item.kind, item.name.lower())] = item
    return sorted(merged.values(), key=lambda item: (item.kind, item.name.lower(), item.source))


def catalog_signature(items: List[OpenCodeItem]) -> list[tuple[str, str, str, str, int]]:
    signature = []
    for item in items:
        try:
            modified = int(item.path.stat().st_mtime)
        except OSError:
            modified = 0
        signature.append((item.kind, item.name, item.source, str(item.path), modified))
    return sorted(signature)


def selection_path(workspace_root: Union[str, Path]) -> Path:
    return Path(workspace_root) / ".nano" / "opencode_selection.json"


def load_selection(workspace_root: Union[str, Path]) -> Dict[str, List[str]]:
    selection = {kind: [] for kind in _KINDS}
    path = selection_path(workspace_root)
    if not path.exists():
        return selection
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return selection
    for kind in _KINDS:
        values = data.get(kind, [])
        if isinstance(values, list):
            selection[kind] = sorted({str(value) for value in values if _NAME_RE.fullmatch(str(value))})
    return selection


def save_selection(workspace_root: Union[str, Path], selection: Dict[str, List[str]]) -> Path:
    target = selection_path(workspace_root)
    target.parent.mkdir(parents=True, exist_ok=True)
    clean = {
        kind: sorted({str(value) for value in selection.get(kind, []) if _NAME_RE.fullmatch(str(value))})
        for kind in _KINDS
    }
    target.write_text(json.dumps(clean, indent=2, ensure_ascii=False), encoding="utf-8")
    return target


def set_selected(workspace_root: Union[str, Path], kind: str, names: List[str]) -> Path:
    selection = load_selection(workspace_root)
    if kind in selection:
        selection[kind] = [str(name) for name in names]
    return save_selection(workspace_root, selection)


def toggle_selected(workspace_root: Union[str, Path], kind: str, name: str) -> Path:
    selection = load_selection(workspace_root)
    if kind not in selection or not _NAME_RE.fullmatch(str(name)):
        raise ValueError("entrada de catálogo inválida")
    current = selection[kind]
    if name in current:
        current.remove(name)
    else:
        current.append(name)
    return save_selection(workspace_root, selection)


def selected_items(items: List[OpenCodeItem], workspace_root: Union[str, Path]) -> List[OpenCodeItem]:
    selection = load_selection(workspace_root)
    return [
        item
        for item in items
        if item.kind in selection and item.name in selection[item.kind]
    ]


def select_auto_skills(
    items: List[OpenCodeItem],
    goal: str,
    excluded: List[str] | None = None,
    limit: int = 2,
) -> List[OpenCodeItem]:
    excluded_names = {str(name).lower() for name in (excluded or [])}
    candidates = [
        item
        for item in items
        if item.kind == "skills" and item.auto and item.name.lower() not in excluded_names
    ]
    if not candidates or limit <= 0:
        return []

    goal_words = {word.lower() for word in _WORD_RE.findall(str(goal or ""))}
    if not goal_words:
        return []

    def rank(item: OpenCodeItem):
        words = {word.lower() for word in _WORD_RE.findall(f"{item.name} {item.description}")}
        return (-len(goal_words & words), item.name.lower())

    relevant = [item for item in candidates if -rank(item)[0] > 0]
    return sorted(relevant, key=rank)[: max(1, min(limit, 2))]


def build_prompt_prefix(items: List[OpenCodeItem]) -> str:
    prefixes = [f"/{item.name}" for item in items if item.kind == "skills"]
    return "\n".join(prefixes) + ("\n" if prefixes else "")


class OpenCodeCatalog:
    def __init__(self, workspace_root: Union[str, Path]) -> None:
        self.workspace_root = Path(workspace_root)
        self.items: List[OpenCodeItem] = []
        self._signature: list = []
        self.refresh()

    def refresh(self) -> List[OpenCodeItem]:
        self.items = load_catalog(self.workspace_root)
        self._signature = catalog_signature(self.items)
        event_bus.emit(
            Events.OPENCODE_CATALOG_RELOADED,
            {"count": len(self.items), "workspace": str(self.workspace_root)},
        )
        return self.items

    def has_changed(self) -> bool:
        return catalog_signature(load_catalog(self.workspace_root)) != self._signature

    def selected(self) -> List[OpenCodeItem]:
        return selected_items(self.items, self.workspace_root)

    def prompt_prefix(self) -> str:
        return build_prompt_prefix(self.selected())

    def auto_prefix(self, goal: str, limit: int = 2) -> tuple[str, List[OpenCodeItem]]:
        manual = self.selected()
        auto = select_auto_skills(
            self.items,
            goal,
            excluded=[item.name for item in manual],
            limit=limit,
        )
        return build_prompt_prefix(auto), auto
