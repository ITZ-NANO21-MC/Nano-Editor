"""Descubrimiento y ejecución de comandos Markdown del agente."""
from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path

_COMMAND_RE = re.compile(r"^\s*/([A-Za-z0-9_-]+)(?:\s+(.*))?$")
_SECRET_RE = re.compile(
    r"(api[_ -]?key|token|secret|password)\s*=\s*\S+", re.IGNORECASE
)


@dataclass(frozen=True)
class CommandSpec:
    name: str
    description: str
    body: str
    source: str
    agent: str = ""
    model: str = ""


@dataclass(frozen=True)
class CommandResolution:
    prompt: str
    agent: str = ""
    model: str = ""


def _redact(text: str) -> str:
    return _SECRET_RE.sub("[REDACTED]", text)


def _parse(path: Path, source: str) -> CommandSpec | None:
    try:
        raw = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    if not raw.startswith("---"):
        return None
    parts = raw.split("---", 2)
    if len(parts) < 3:
        return None
    metadata = {}
    for line in parts[1].splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        metadata[key.strip().lower()] = value.strip().strip("\"'")
    name = metadata.get("name") or path.stem
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", name):
        return None
    return CommandSpec(
        name=name,
        description=str(metadata.get("description") or "")[:200],
        body=_redact(parts[2].strip())[:8000],
        source=source,
        agent=str(metadata.get("agent") or ""),
        model=str(metadata.get("model") or ""),
    )


def _directories(workspace_root: str) -> list[tuple[Path, str]]:
    root = Path(workspace_root or os.getcwd())
    entries = [
        (Path.home() / ".config" / "opencode" / "commands", "global"),
        (root / ".opencode" / "commands", "workspace"),
        (root / ".nano" / "opencode" / "commands", "bundle"),
        (root / ".nano" / "commands", "user"),
    ]
    extra = os.environ.get("OPENCODE_COMMANDS_PATH", "")
    for index, entry in enumerate(
        [item for item in extra.split(os.pathsep) if item.strip()]
    ):
        entries.append((Path(entry).expanduser(), f"extra-{index}"))
    return entries


def discover_commands(workspace_root: str = "") -> list[CommandSpec]:
    """Descubrir comandos en todas las fuentes; la última gana por nombre."""
    found: dict[str, CommandSpec] = {}
    for directory, source in _directories(workspace_root):
        if not directory.is_dir():
            continue
        for path in sorted(directory.glob("*.md")):
            spec = _parse(path, source)
            if spec is not None:
                found[spec.name] = spec
    return [found[name] for name in sorted(found)]


def list_commands(workspace_root: str = "") -> list[str]:
    return [spec.name for spec in discover_commands(workspace_root)]


def resolve_command(text: str, workspace_root: str = "") -> CommandResolution | None:
    """Resolver ``/nombre argumentos`` a un prompt expandido."""
    match = _COMMAND_RE.match(str(text or ""))
    if match is None:
        return None
    name, arguments = match.group(1), match.group(2) or ""
    for spec in discover_commands(workspace_root):
        if spec.name == name:
            return CommandResolution(
                prompt=spec.body.replace("$ARGUMENTS", arguments),
                agent=spec.agent,
                model=spec.model,
            )
    return None
