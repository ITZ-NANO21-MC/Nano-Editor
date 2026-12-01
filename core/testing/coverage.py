"""Integración opcional con coverage.py."""
import importlib.util
import json
import os
import subprocess
import sys
from dataclasses import dataclass, field

from logger import logger


@dataclass
class CoverageData:
    """Líneas ejecutadas y no ejecutadas por fichero."""

    files: dict[str, set[int]] = field(default_factory=dict)
    missing: dict[str, set[int]] = field(default_factory=dict)

    def lines_for(self, path: str) -> tuple:
        """Devuelve (ejecutadas, faltantes) para un fichero."""
        normalized = os.path.normpath(path)
        for key, lines in self.files.items():
            if os.path.normpath(key) == normalized:
                return lines, self.missing.get(key, set())
        return set(), set()


class CoverageReader:
    """Ejecuta coverage.py y lee su informe JSON."""

    @staticmethod
    def available() -> bool:
        try:
            return importlib.util.find_spec("coverage") is not None
        except (ImportError, ValueError):
            return False

    @staticmethod
    def run(
        root_dir: str,
        target: str | None = None,
        data_file: str = ".coverage",
        json_file: str = ".nano/coverage.json",
    ) -> bool:
        """Generar el informe JSON de cobertura."""
        if not CoverageReader.available():
            logger.warning("coverage.py no está instalado; se omite la cobertura")
            return False
        command = [
            sys.executable, "-m", "coverage", "run",
            "--data-file", data_file, "-m", "pytest", "-q", "-p", "no:cacheprovider",
        ]
        if target:
            command.append(target)
        try:
            result = subprocess.run(command, cwd=root_dir, capture_output=True, text=True)
            if result.returncode not in (0, 1):
                logger.error(f"coverage run falló: {result.stderr[-400:]}")
                return False
            os.makedirs(os.path.dirname(os.path.abspath(json_file)), exist_ok=True)
            report = subprocess.run(
                [sys.executable, "-m", "coverage", "json", "--data-file", data_file,
                 "-o", json_file],
                cwd=root_dir, capture_output=True, text=True,
            )
            return report.returncode == 0
        except OSError as exc:
            logger.error(f"No se pudo ejecutar coverage.py: {exc}")
            return False

    @staticmethod
    def load(json_file: str) -> CoverageData:
        """Leer un informe JSON de coverage.py."""
        data = CoverageData()
        try:
            with open(json_file, encoding="utf-8") as handle:
                report = json.load(handle)
        except (OSError, ValueError) as exc:
            logger.warning(f"No se pudo leer la cobertura: {exc}")
            return data
        for path, info in report.get("files", {}).items():
            data.files[path] = set(info.get("executed_lines", []))
            data.missing[path] = set(info.get("missing_lines", []))
        return data
