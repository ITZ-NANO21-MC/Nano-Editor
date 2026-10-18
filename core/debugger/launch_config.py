"""LaunchConfigManager: loads and validates VS Code-style ``launch.json``.

Decoupled from the UI and from the workspace internals so it can be tested
with plain dictionaries.
"""
import json
import os
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from logger import logger

DEFAULT_FILENAME = "launch.json"
SUPPORTED_TYPES = ("python", "debugpy")
SUPPORTED_REQUESTS = ("launch", "attach")


@dataclass
class LaunchConfiguration:
    """A single debug configuration entry."""

    name: str
    type: str = "python"
    request: str = "launch"
    program: str = "${file}"
    args: List[str] = field(default_factory=list)
    cwd: str = "${workspaceFolder}"
    env: Dict[str, str] = field(default_factory=dict)
    console: str = "integratedTerminal"
    stop_on_entry: bool = False
    just_my_code: bool = True

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "type": self.type,
            "request": self.request,
            "program": self.program,
            "args": list(self.args),
            "cwd": self.cwd,
            "env": dict(self.env),
            "console": self.console,
            "stopOnEntry": self.stop_on_entry,
            "justMyCode": self.just_my_code,
        }

    @staticmethod
    def from_dict(data: dict) -> "LaunchConfiguration":
        return LaunchConfiguration(
            name=str(data.get("name", "Untitled")),
            type=str(data.get("type", "python")),
            request=str(data.get("request", "launch")),
            program=str(data.get("program", "${file}")),
            args=list(data.get("args", []) or []),
            cwd=str(data.get("cwd", "${workspaceFolder}")),
            env=dict(data.get("env") or {}),
            console=data.get("console", "integratedTerminal"),
            stop_on_entry=bool(data.get("stopOnEntry", False)),
            just_my_code=bool(data.get("justMyCode", True)),
        )


class LaunchConfigManager:
    """Loads, validates and stores launch configurations."""

    def __init__(self):
        self._configurations: List[LaunchConfiguration] = []
        self._version: str = "0.2.0"

    @property
    def configurations(self) -> List[LaunchConfiguration]:
        return list(self._configurations)

    @property
    def version(self) -> str:
        return self._version

    # ── parsing / validation ────────────────────────────────────
    @staticmethod
    def parse(data: dict) -> List[LaunchConfiguration]:
        """Parse a ``launch.json``-shaped dict into configurations.

        Raises ``ValueError`` if the top-level structure is not a dict with a
        ``configurations`` list.
        """
        if not isinstance(data, dict):
            raise ValueError("launch.json root must be an object")
        raw = data.get("configurations")
        if raw is None:
            return []
        if not isinstance(raw, list):
            raise ValueError("'configurations' must be a list")

        configs = []
        for entry in raw:
            if not isinstance(entry, dict):
                logger.warning("Skipping non-object launch configuration")
                continue
            if not LaunchConfigManager.validate(entry):
                logger.warning(f"Invalid launch configuration skipped: {entry.get('name')}")
                continue
            configs.append(LaunchConfiguration.from_dict(entry))
        return configs

    @staticmethod
    def validate(entry: dict) -> bool:
        """Return True if a raw config entry has the required fields."""
        if not isinstance(entry, dict):
            return False
        if not entry.get("name"):
            return False
        if entry.get("type") and entry["type"] not in SUPPORTED_TYPES:
            return False
        if entry.get("request") and entry["request"] not in SUPPORTED_REQUESTS:
            return False
        if "args" in entry and not isinstance(entry["args"], list):
            return False
        if "env" in entry and not isinstance(entry["env"], dict):
            return False
        return True

    @staticmethod
    def default_data() -> dict:
        """Return the default ``launch.json`` structure."""
        return {
            "version": "0.2.0",
            "configurations": [
                {
                    "name": "Python: Current File",
                    "type": "python",
                    "request": "launch",
                    "program": "${file}",
                    "console": "integratedTerminal",
                    "justMyCode": True,
                }
            ],
        }

    # ── io ──────────────────────────────────────────────────────
    def load(self, path: str) -> List[LaunchConfiguration]:
        """Load configurations from a ``launch.json`` file path."""
        if not path or not os.path.isfile(path):
            logger.info(f"launch.json not found at {path}, using defaults")
            self.set_configurations(self.parse(self.default_data()))
            return self.get_configurations()

        try:
            with open(path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
        except (OSError, json.JSONDecodeError) as e:
            logger.error(f"Failed to read launch.json: {e}")
            self.set_configurations(self.parse(self.default_data()))
            return self.configurations

        self._configurations = self.parse(data)
        return self.get_configurations()

    def load_from_workspace(self, workspace_dir: str, subdir: str = ".nano") -> list:
        """Load ``<workspace>/.nano/launch.json`` if present."""
        path = os.path.join(workspace_dir, subdir, DEFAULT_FILENAME)
        return self.load(path)

    def save(self, path: str) -> bool:
        """Write the current configurations to ``path``."""
        data = {
            "version": "0.2.0",
            "configurations": [c.to_dict() for c in self._configurations],
        }
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(data, fh, indent=4)
            return True
        except OSError as e:
            logger.error(f"Failed to save launch.json: {e}")
            return False

    # ── query ───────────────────────────────────────────────────
    def get_configurations(self) -> list:
        return list(self._configurations)

    def get_by_name(self, name: str) -> Optional[LaunchConfiguration]:
        for config in self._configurations:
            if config.name == name:
                return config
        return None

    def add_configuration(self, config: LaunchConfiguration) -> None:
        self._configurations.append(config)

    def set_configurations(self, configs: list) -> None:
        self._configurations = list(configs)
