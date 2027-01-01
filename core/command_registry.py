"""Registro de slash commands de TUI con expansión de argumentos (T-106).

Lee `~/.config/opencode/commands/*.md` y `.opencode/commands/*.md`, fusiona los
comandos anunciados por ACP y aplica precedencia: proyecto > global > eventos ACP.
"""
from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

_ARGUMENT = re.compile(r"\$\{?ARGUMENTS\}?")
_POSITIONAL = re.compile(r"\$([1-9])\b")


@dataclass(frozen=True)
class SlashCommand:
    name: str
    description: str = ""
    template: str = ""
    source: str = "acp"


class CommandRegistry:
    """Fuente única de comandos `/` para el panel IA."""

    def __init__(
        self,
        workspace_root: str | Path | None = None,
        home_dir: str | Path | None = None,
        global_dir: str | Path | None = None,
        project_dir: str | Path | None = None,
    ) -> None:
        self.workspace_root = Path(workspace_root or ".").expanduser().resolve()
        self.home_dir = Path(home_dir or Path.home()).expanduser().resolve()
        self.global_dir = Path(global_dir) if global_dir is not None else self.home_dir / ".config" / "opencode" / "commands"
        self.project_dir = Path(project_dir) if project_dir is not None else self.workspace_root / ".opencode" / "commands"
        self.acp_session_id: str | None = None
        self._acp: dict[str, SlashCommand] = {}
        self._commands: dict[str, SlashCommand] = {}
        self.reload()

    @staticmethod
    def _parse_markdown(text: str, name: str, source: str) -> SlashCommand:
        lines = text.splitlines()
        description = ""
        body = text
        if lines and lines[0].strip() == "---":
            end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
            if end is not None:
                for line in lines[1:end]:
                    if line.lower().startswith("description:"):
                        description = line.split(":", 1)[1].strip().strip("'\"")
                body = "\n".join(lines[end + 1:]).strip()
        if not description:
            first = next((line.strip() for line in body.splitlines() if line.strip()), "")
            description = first.lstrip("#/").strip()
        return SlashCommand(name=name, description=description, template=body, source=source)

    def _load_dir(self, directory: Path, source: str) -> dict[str, SlashCommand]:
        result: dict[str, SlashCommand] = {}
        if not directory.is_dir():
            return result
        for path in sorted(directory.glob("*.md")):
            try:
                name = path.stem.lstrip("/").lower()
                if name:
                    result[name] = self._parse_markdown(
                        path.read_text(encoding="utf-8", errors="replace"), name, source
                    )
            except OSError:
                continue
        return result

    def reload(self) -> None:
        self._commands = {}
        self._commands.update(self._acp)
        self._commands.update(self._load_dir(self.global_dir, "global"))
        self._commands.update(self._load_dir(self.project_dir, "project"))

    def register_acp_commands(self, names: Iterable[str], session_id: str | None = None) -> None:
        """Integra comandos anunciados por ACP sin sobrescribir archivos locales."""
        self.acp_session_id = session_id
        self._acp = {}
        for raw in names or ():
            name = str(raw).lstrip("/").strip().lower()
            if name:
                self._acp[name] = SlashCommand(
                    name=name, description="Comando anunciado por ACP", template="", source="acp"
                )
        self.reload()

    def commands(self) -> dict[str, SlashCommand]:
        return dict(self._commands)

    def names(self) -> list[str]:
        return sorted(self._commands)

    def get(self, name: str) -> SlashCommand | None:
        return self._commands.get(str(name or "").lstrip("/").strip().lower())

    def complete(self, prefix: str) -> list[str]:
        needle = str(prefix or "").lstrip("/").strip().lower()
        return [name for name in self.names() if name.startswith(needle)]

    def expand(self, name: str, args: str = "") -> str:
        """Expande `$ARGUMENTS` y `$1`..`$9` en la plantilla del comando."""
        command = self.get(name)
        if command is None:
            return ""
        text = args or ""
        tokens = text.split()
        if not command.template:
            return f"/{command.name} {text}".strip()
        expanded = _ARGUMENT.sub(lambda _: text, command.template)
        expanded = _POSITIONAL.sub(lambda m: tokens[int(m.group(1)) - 1] if int(m.group(1)) <= len(tokens) else "", expanded)
        return expanded.strip()

    def expand_input(self, raw_input: str) -> str:
        """Expande `/comando argumentos` o devuelve el texto sin cambios."""
        value = str(raw_input or "").strip()
        if not value.startswith("/"):
            return value
        head, _, rest = value[1:].partition(" ")
        if self.get(head) is None:
            return value
        return self.expand(head, rest.strip())
