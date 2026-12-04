"""TestRunner: discovery and execution of the project test suite.

The runner works in two steps:

1. **Discovery** walks the test folders and parses them with ``ast`` to build
   the tree shown by the Test Explorer, without executing anything.
2. **Execution** spawns ``python -m core.testing._pytest_collector`` as a
   subprocess, so the IDE process is never polluted by pytest and the run can
   be cancelled safely.

Both steps are decoupled from the UI: listeners receive the events.
"""
import ast
import json
import os
import subprocess
import sys
import threading
import time
from dataclasses import dataclass
from typing import Callable, List, Optional

from core.testing._pytest_collector import RESULT_MARKER, SUMMARY_MARKER
from core.testing.test_history import RunnerConfig, TestHistoryStore
from core.testing.test_result import TestResult, TestRunSummary
from logger import logger

COLLECTOR_MODULE = "core.testing._pytest_collector"
IGNORED_DIRS = {"__pycache__", ".git", ".venv", "venv", "node_modules", "legacy"}


@dataclass
class DiscoveredTest:
    """A test found during discovery."""

    node_id: str
    name: str
    file: str
    line: int = 0
    class_name: str = ""

    @property
    def is_method(self) -> bool:
        return bool(self.class_name)

    def to_dict(self) -> dict:
        return {
            "node_id": self.node_id,
            "name": self.name,
            "file": self.file,
            "line": self.line,
            "class_name": self.class_name,
        }


def discover_tests(path: str, root_dir: Optional[str] = None) -> List[DiscoveredTest]:
    """Discover the tests of a file or folder without running them.

    Args:
        path: A test file or a folder containing tests.
        root_dir: Base directory used to build the node ids.

    Returns:
        The list of discovered tests, ordered by file and position.
    """
    target = os.path.abspath(path)
    base = os.path.abspath(root_dir) if root_dir else os.getcwd()

    if os.path.isfile(target):
        files = [target]
    else:
        files = []
        for dirpath, dirnames, filenames in os.walk(target):
            dirnames[:] = [d for d in dirnames if d not in IGNORED_DIRS and not d.startswith(".")]
            for filename in sorted(filenames):
                if filename.startswith("test_") and filename.endswith(".py"):
                    files.append(os.path.join(dirpath, filename))

    discovered: List[DiscoveredTest] = []
    for file_path in sorted(files):
        discovered.extend(_parse_test_file(file_path, base))
    return discovered


def _parse_test_file(file_path: str, base: str) -> List[DiscoveredTest]:
    """Parse a test file and return the tests it declares."""
    try:
        with open(file_path, "r", encoding="utf-8") as fh:
            source = fh.read()
        tree = ast.parse(source, filename=file_path)
    except (OSError, SyntaxError, ValueError) as e:
        logger.warning(f"Cannot parse test file '{file_path}': {e}")
        return []

    try:
        relative = os.path.relpath(file_path, base)
    except ValueError:
        relative = file_path

    discovered: List[DiscoveredTest] = []
    for node in tree.body:
        if isinstance(node, ast.ClassDef) and node.name.startswith("Test"):
            for item in node.body:
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)) and item.name.startswith("test"):
                    discovered.append(
                        DiscoveredTest(
                            node_id=f"{relative}::{node.name}::{item.name}",
                            name=item.name,
                            file=relative,
                            line=item.lineno,
                            class_name=node.name,
                        )
                    )
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test"):
            discovered.append(
                DiscoveredTest(
                    node_id=f"{relative}::{node.name}",
                    name=node.name,
                    file=relative,
                    line=node.lineno,
                )
            )
    return discovered


class TestRunner:
    """Runs the test suite in a subprocess and streams the results."""

    def __init__(self, python_executable: Optional[str] = None, root_dir: Optional[str] = None,
                 history_dir: Optional[str] = None):
        self.root_dir = os.path.abspath(root_dir) if root_dir else os.getcwd()
        self.history = TestHistoryStore(history_dir) if history_dir else None
        self.config = self.history.load_config() if self.history else RunnerConfig()
        self.python_executable = python_executable or self.config.python_executable or sys.executable
        self._listeners: List[Callable] = []
        self._process: Optional[subprocess.Popen] = None
        self._thread: Optional[threading.Thread] = None
        self._running = False
        self._lock = threading.Lock()

    def get_config(self) -> RunnerConfig:
        return self.config

    def update_config(self, **changes) -> RunnerConfig:
        for key, value in changes.items():
            if hasattr(self.config, key):
                setattr(self.config, key, value)
        if self.history:
            self.history.save_config(self.config)
        return self.config

    def _record(self, summary: TestRunSummary, target: Optional[str] = None) -> None:
        if self.history:
            self.history.append_run(summary, target)

    # ── listeners ───────────────────────────────────────────────
    def add_listener(self, callback: Callable) -> None:
        """Register a callback invoked as ``callback(event, payload)``."""
        self._listeners.append(callback)

    def remove_listener(self, callback: Callable) -> None:
        """Unregister a previously added listener."""
        if callback in self._listeners:
            self._listeners.remove(callback)

    def _notify(self, event: str, payload=None) -> None:
        for callback in list(self._listeners):
            try:
                callback(event, payload)
            except Exception as e:  # pragma: no cover - defensive
                logger.error(f"Error in TestRunner listener: {e}")

    # ── state ───────────────────────────────────────────────────
    @property
    def is_running(self) -> bool:
        return self._running

    # ── discovery ───────────────────────────────────────────────
    def discover(self, path: Optional[str] = None) -> List[DiscoveredTest]:
        """Discover the tests of ``path`` (defaults to the ``tests`` folder)."""
        target = path or os.path.join(self.root_dir, "tests")
        if not os.path.isdir(target) and not os.path.isfile(target):
            return []
        return discover_tests(target, self.root_dir)

    # ── execution ───────────────────────────────────────────────
    def build_command(self, target: Optional[str] = None, extra_args: Optional[List[str]] = None) -> List[str]:
        """Build the command used to run the tests."""
        command = [
            self.python_executable,
            "-m",
            COLLECTOR_MODULE,
            "-p", "no:cacheprovider",
            "--tb=short",
            "-q",
        ]
        effective_target = target or self.config.target
        effective_args = extra_args if extra_args is not None else self.config.extra_args
        if effective_target:
            command.append(effective_target)
        if effective_args:
            command.extend(effective_args)
        return command

    def run(self, target: Optional[str] = None, extra_args: Optional[List[str]] = None,
            timeout: Optional[float] = None) -> TestRunSummary:
        """Run the tests synchronously and return the summary."""
        effective_target = target or self.config.target
        effective_timeout = timeout if timeout is not None else self.config.timeout
        summary = TestRunSummary(started_at=time.time(), target=effective_target or "")
        command = self.build_command(target, extra_args)

        try:
            process = subprocess.run(
                command,
                cwd=self.root_dir,
                capture_output=True,
                text=True,
                timeout=effective_timeout,
            )
        except subprocess.TimeoutExpired:
            summary.finished_at = time.time()
            summary.output = "Timeout"
            self._record(summary, effective_target)
            return summary
        except OSError as e:
            logger.error(f"Failed to run tests: {e}")
            summary.finished_at = time.time()
            summary.output = str(e)
            self._record(summary, effective_target)
            return summary

        summary.finished_at = time.time()
        summary.output = (process.stdout or "") + (process.stderr or "")
        summary.exit_code = process.returncode
        summary.results = self._parse_results(process.stdout or "")
        self._record(summary, effective_target)
        return summary

    def run_async(self, target: Optional[str] = None, extra_args: Optional[List[str]] = None) -> bool:
        """Run the tests in a background thread, streaming the results.

        Returns False when a run is already in progress.
        """
        with self._lock:
            if self._running:
                return False
            self._running = True

        effective_target = target or self.config.target
        self._notify("started", {"target": effective_target})
        self._thread = threading.Thread(
            target=self._run_worker, args=(target, extra_args), daemon=True
        )
        self._thread.start()
        return True

    def _run_worker(self, target, extra_args):
        """Body of the background thread: run pytest and stream the results."""
        summary = TestRunSummary(started_at=time.time())
        command = self.build_command(target, extra_args)

        try:
            self._process = subprocess.Popen(
                command,
                cwd=self.root_dir,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
            )
        except OSError as e:
            logger.error(f"Failed to run tests: {e}")
            summary.finished_at = time.time()
            summary.output = str(e)
            summary.target = target or self.config.target or ""
            with self._lock:
                self._running = False
            self._record(summary, summary.target)
            self._notify("finished", summary)
            return

        collected: List[TestResult] = []
        try:
            for line in self._process.stdout:
                result = self._parse_result_line(line)
                if result is not None:
                    collected.append(result)
                    self._notify("result", result)
                    continue
                if SUMMARY_MARKER in line:
                    payload = self._parse_summary_line(line)
                    if payload is not None:
                        summary.exit_code = payload.get("exit_code", 0)
        finally:
            try:
                self._process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self._process.kill()
            self._process = None

        summary.results = collected
        summary.finished_at = time.time()
        summary.target = target or self.config.target or ""
        with self._lock:
            self._running = False
        self._record(summary, summary.target)
        self._notify("finished", summary)

    def cancel(self) -> bool:
        """Stop a running test execution."""
        process = self._process
        if process is None:
            return False
        try:
            process.terminate()
            return True
        except OSError:
            return False

    # ── parsing ─────────────────────────────────────────────────
    @staticmethod
    def _parse_result_line(line: str) -> Optional[TestResult]:
        """Parse a ``__NANO_TEST_RESULT__`` line into a ``TestResult``."""
        if RESULT_MARKER not in line:
            return None
        try:
            payload = json.loads(line.split(RESULT_MARKER, 1)[1].strip())
        except (json.JSONDecodeError, IndexError):
            return None
        return TestResult.from_dict(payload)

    @staticmethod
    def _parse_summary_line(line: str) -> Optional[dict]:
        """Parse a ``__NANO_TEST_SUMMARY__`` line."""
        if SUMMARY_MARKER not in line:
            return None
        try:
            return json.loads(line.split(SUMMARY_MARKER, 1)[1].strip())
        except (json.JSONDecodeError, IndexError):
            return None

    def _parse_results(self, output: str) -> List[TestResult]:
        """Parse every result contained in a captured output."""
        results = []
        for line in output.splitlines():
            result = self._parse_result_line(line)
            if result is not None:
                results.append(result)
        return results
