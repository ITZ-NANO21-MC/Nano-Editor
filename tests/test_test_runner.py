"""Tests for T-028/T-029: TestResult, discovery and TestRunner."""
import os
import time

from core.testing import (
    FAILED,
    PASSED,
    TestResult,
    TestRunSummary,
    TestRunner,
    discover_tests,
)
from core.testing.test_result import ERROR

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def test_test_result_properties():
    failed = TestResult(node_id="t::x", status=FAILED)
    assert failed.is_failure is True
    assert failed.is_passed is False

    passed = TestResult(node_id="t::y", status=PASSED)
    assert passed.is_failure is False
    assert passed.is_passed is True


def test_test_run_summary_counts():
    summary = TestRunSummary(
        results=[
            TestResult(node_id="a", status=PASSED),
            TestResult(node_id="b", status=FAILED),
            TestResult(node_id="c", status=ERROR),
            TestResult(node_id="d", status=PASSED),
        ],
        started_at=1.0,
        finished_at=2.5,
    )

    assert summary.total == 4
    assert summary.passed == 2
    assert summary.failed == 2
    assert summary.duration == 1.5
    assert summary.success is False


def test_discover_tests_finds_test_functions(tmp_path):
    test_file = tmp_path / "test_sample.py"
    test_file.write_text(
        "class TestFoo:\n"
        "    def test_one(self):\n"
        "        pass\n\n"
        "def test_two():\n"
        "    assert True\n"
    )

    discovered = discover_tests(test_file, root_dir=str(tmp_path))
    node_ids = [t.node_id for t in discovered]

    assert any("TestFoo" in n and "test_one" in n for n in node_ids)
    assert any(n.endswith("test_two") for n in node_ids)


def test_test_runner_discovers_folder(tmp_path):
    tests_dir = tmp_path / "tests"
    tests_dir.mkdir()
    (tests_dir / "test_x.py").write_text("def test_a():\n    pass\n")

    runner = TestRunner(root_dir=str(tmp_path))
    discovered = runner.discover(str(tests_dir))

    assert len(discovered) == 1
    assert discovered[0].name == "test_a"


def test_test_runner_runs_tests_sync(tmp_path):
    tests_dir = tmp_path / "tests"
    tests_dir.mkdir()
    (tests_dir / "test_ok.py").write_text(
        "def test_passing():\n"
        "    assert 1 + 1 == 2\n"
    )

    runner = TestRunner(root_dir=REPO_ROOT)
    summary = runner.run(str(tests_dir / "test_ok.py"))

    assert summary.total >= 1
    statuses = [r.status for r in summary.results]
    assert "passed" in statuses


def test_test_runner_streams_results_async(tmp_path):
    tests_dir = tmp_path / "tests"
    tests_dir.mkdir()
    (tests_dir / "test_stream.py").write_text(
        "def test_one():\n"
        "    assert True\n\n"
        "def test_two():\n"
        "    assert True\n"
    )

    runner = TestRunner(root_dir=REPO_ROOT)
    events = []

    def listener(event, payload):
        events.append((event, payload))

    runner.add_listener(listener)
    started = runner.run_async(str(tests_dir / "test_stream.py"))
    assert started is True

    for _ in range(200):
        if events and events[-1][0] == "finished":
            break
        time.sleep(0.05)

    finished_events = [e for e, p in events if e == "finished"]
    assert finished_events
    summary = [p for e, p in events if e == "finished"][-1]
    assert summary.total >= 2
