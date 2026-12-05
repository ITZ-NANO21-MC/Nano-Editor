"""Detección determinista de fallos en salidas de terminal."""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional

_FILE_LINE_RE = re.compile(r'File "([^"]+)", line (\d+)')
_ERROR_LINE_RE = re.compile(r"^\s*([A-Za-z_][\w.]*(?:Error|Exception)):\s*(.+)$", re.MULTILINE)
_FAILED_TEST_RE = re.compile(r"^FAILED\s+(.+?)(?:\s+-\s+(.+))?$", re.MULTILINE)
_MODULE_RE = re.compile(r"ModuleNotFoundError: No module named ['\"]([^'\"]+)['\"]")
_FILE_NOT_FOUND_RE = re.compile(
    r"(?:FileNotFoundError|No such file or directory):\s*(?:\[Errno \d+\]\s*)?['\"]([^'\"]+)['\"]",
    re.IGNORECASE,
)
_SYNTAX_RE = re.compile(r"SyntaxError:\s*(.+)")
_PERMISSION_RE = re.compile(r"(?:PermissionError|Permission denied)[:\s]*(.*)", re.IGNORECASE)
_NPM_RE = re.compile(r"npm ERR!\s*(.+)")
_GIT_RE = re.compile(r"(?:fatal|error):\s*(.+)", re.IGNORECASE)


@dataclass(frozen=True)
class BugDetection:
    kind: str
    message: str
    file: str = ""
    line: int = 0
    evidence: str = ""
    severity: str = "error"

    def to_dict(self) -> dict:
        return {
            "kind": self.kind,
            "message": self.message,
            "file": self.file,
            "line": self.line,
            "evidence": self.evidence,
            "severity": self.severity,
        }


def _last_file_line(text: str) -> tuple[str, int]:
    matches = list(_FILE_LINE_RE.finditer(text))
    if not matches:
        return "", 0
    match = matches[-1]
    return match.group(1), int(match.group(2))


def detect_terminal_bug(output: str) -> Optional[BugDetection]:
    if not output or not output.strip():
        return None
    text = output.strip()
    file_path, line_number = _last_file_line(text)

    module = _MODULE_RE.search(text)
    if module:
        return BugDetection(
            kind="missing_dependency",
            message=f"Falta el módulo {module.group(1)}",
            file=file_path,
            line=line_number,
            evidence=module.group(0),
        )

    missing_file = _FILE_NOT_FOUND_RE.search(text)
    if missing_file:
        return BugDetection(
            kind="missing_file",
            message=f"No existe el archivo {missing_file.group(1)}",
            file=file_path or missing_file.group(1),
            line=line_number,
            evidence=missing_file.group(0),
        )

    syntax = _SYNTAX_RE.search(text)
    if syntax:
        return BugDetection(
            kind="syntax_error",
            message=syntax.group(1).strip(),
            file=file_path,
            line=line_number,
            evidence=syntax.group(0),
        )

    failed_test = _FAILED_TEST_RE.search(text)
    if failed_test:
        return BugDetection(
            kind="test_failure",
            message=failed_test.group(2) or failed_test.group(1).strip(),
            file=failed_test.group(1).strip(),
            evidence=failed_test.group(0),
        )

    error_line = _ERROR_LINE_RE.search(text)
    if error_line:
        return BugDetection(
            kind="runtime_error",
            message=f"{error_line.group(1)}: {error_line.group(2).strip()}",
            file=file_path,
            line=line_number,
            evidence=error_line.group(0),
        )

    permission = _PERMISSION_RE.search(text)
    if permission:
        return BugDetection(
            kind="permission_error",
            message=permission.group(1).strip() or "Permiso denegado",
            file=file_path,
            line=line_number,
            evidence=permission.group(0),
        )

    npm = _NPM_RE.search(text)
    if npm:
        return BugDetection(
            kind="dependency_error",
            message=npm.group(1).strip(),
            evidence=npm.group(0),
        )

    git = _GIT_RE.search(text)
    if git:
        return BugDetection(
            kind="git_error",
            message=git.group(1).strip(),
            evidence=git.group(0),
        )

    return None
