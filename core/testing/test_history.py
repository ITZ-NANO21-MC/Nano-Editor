"""Persistencia del historial y la configuración del runner de tests."""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from logger import logger

from core.testing.test_result import TestRunSummary

HISTORY_FILE = "history.json"
CONFIG_FILE = "config.json"


@dataclass
class RunnerConfig:
    python_executable: Optional[str] = None
    target: Optional[str] = None
    extra_args: list[str] = field(default_factory=list)
    timeout: Optional[float] = None
    max_history: int = 50

    def to_dict(self) -> dict:
        return {
            "python_executable": self.python_executable,
            "target": self.target,
            "extra_args": list(self.extra_args),
            "timeout": self.timeout,
            "max_history": self.max_history,
        }

    @staticmethod
    def from_dict(data: dict) -> "RunnerConfig":
        if not isinstance(data, dict):
            return RunnerConfig()

        raw_args = data.get("extra_args", [])
        if not isinstance(raw_args, (list, tuple)):
            raw_args = []
        extra_args = [str(arg) for arg in raw_args if isinstance(arg, (str, int, float))]

        try:
            max_history = int(data.get("max_history", 50))
        except (TypeError, ValueError):
            max_history = 50
        max_history = max(1, min(max_history, 500))

        raw_timeout = data.get("timeout")
        try:
            timeout = float(raw_timeout) if raw_timeout is not None else None
        except (TypeError, ValueError):
            timeout = None

        python_executable = data.get("python_executable")
        target = data.get("target")

        return RunnerConfig(
            python_executable=str(python_executable) if python_executable else None,
            target=str(target) if target else None,
            extra_args=extra_args,
            timeout=timeout,
            max_history=max_history,
        )


def _read_json(path: Path, default):
    if not path.exists():
        return default
    try:
        with path.open(encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, json.JSONDecodeError) as e:
        logger.warning(f"No se pudo leer {path}: {e}")
        return default


def _write_json(path: Path, data) -> bool:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        temp = path.with_name(path.name + ".tmp")
        with temp.open("w", encoding="utf-8") as handle:
            json.dump(data, handle, indent=2, ensure_ascii=False)
        os.replace(temp, path)
        return True
    except OSError as e:
        logger.error(f"No se pudo escribir {path}: {e}")
        return False


class TestHistoryStore:
    """Guarda configuración y ejecuciones bajo ``.nano/testing``."""

    def __init__(self, directory: str | Path):
        self.directory = Path(directory)
        self.config_path = self.directory / CONFIG_FILE
        self.history_path = self.directory / HISTORY_FILE

    def load_config(self) -> RunnerConfig:
        return RunnerConfig.from_dict(_read_json(self.config_path, {}))

    def save_config(self, config: RunnerConfig) -> bool:
        return _write_json(self.config_path, config.to_dict())

    def load_history(self, limit: Optional[int] = None) -> list[dict]:
        data = _read_json(self.history_path, [])
        if not isinstance(data, list):
            return []
        entries = [item for item in data if isinstance(item, dict)]
        if limit is not None:
            return entries[:max(0, limit)]
        return entries

    def append_run(self, summary: TestRunSummary, target: Optional[str] = None) -> dict:
        entry = summary.to_dict()
        if target and not entry.get("target"):
            entry["target"] = target
        entries = self.load_history()
        config = self.load_config()
        entries.insert(0, entry)
        del entries[config.max_history:]
        _write_json(self.history_path, entries)
        return entry

    def clear(self) -> bool:
        try:
            if self.history_path.exists():
                self.history_path.unlink()
            return True
        except OSError as e:
            logger.error(f"No se pudo limpiar {self.history_path}: {e}")
            return False
