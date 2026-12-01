"""Tests T-031/T-032/T-033: cobertura y explorador de tests."""
import os

import pytest

from core.testing import CoverageReader
from core.testing.coverage_highlighter import apply_coverage, clear_coverage
from core.testing.test_runner import DiscoveredTest
from ui.test_explorer import group_tests


def test_coverage_reader_load(tmp_path):
    report = tmp_path / "coverage.json"
    report.write_text(
        '{"files": {"tests/test_a.py": {"executed_lines": [1, 3], '
        '"missing_lines": [2]}}}',
        encoding="utf-8",
    )
    data = CoverageReader.load(str(report))

    covered, missing = data.lines_for("tests/test_a.py")
    assert covered == {1, 3}
    assert missing == {2}
    assert data.lines_for("otro.py") == (set(), set())


def test_coverage_highlighter_uses_tags():
    class Widget:
        def __init__(self):
            self.options = {}
            self.ranges = {"covered": [], "uncovered": []}

        def tag_configure(self, name, **kwargs):
            self.options[name] = kwargs

        def tag_add(self, tag, start, end):
            self.ranges.setdefault(tag, []).append((start, end))

        def tag_remove(self, tag, start, end):
            self.ranges[tag] = []

    widget = Widget()
    assert apply_coverage(widget, [1, 2], [3]) == 3
    assert ("1.0", "1.end") in widget.ranges["covered"]
    assert ("3.0", "3.end") in widget.ranges["uncovered"]

    clear_coverage(widget)
    assert widget.ranges["covered"] == []


def test_test_runner_e2e_reports_result(tmp_path):
    from core.testing import PASSED, TestRunner

    root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    test_file = tmp_path / "test_e2e.py"
    test_file.write_text("def test_ok():\n    assert True\n", encoding="utf-8")

    summary = TestRunner(root_dir=root).run(str(test_file))
    assert summary.total >= 1
    assert PASSED in [result.status for result in summary.results]


def test_group_tests_by_file_and_class():
    tests = [
        DiscoveredTest("tests/a.py::TestA::test_x", "test_x", "tests/a.py", 3, "TestA"),
        DiscoveredTest("tests/a.py::test_y", "test_y", "tests/a.py", 8),
        DiscoveredTest("tests/b.py::TestB::test_z", "test_z", "tests/b.py", 2, "TestB"),
    ]
    grouped = group_tests(tests)

    assert list(grouped) == ["tests/a.py", "tests/b.py"]
    assert grouped["tests/a.py"][""][0].name == "test_y"
    assert grouped["tests/b.py"]["TestB"][0].name == "test_z"


@pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="Requiere display X11")
def test_test_explorer_shows_discovered_tests():
    import customtkinter as ctk

    from core.testing import TestRunner
    from ui.test_explorer import TestExplorer

    root = ctk.CTk()
    root.withdraw()
    runner = TestRunner()
    panel = TestExplorer(root, runner=runner)
    panel.update_idletasks()

    assert panel.tree.get_children("")
    panel.destroy()
    root.destroy()
