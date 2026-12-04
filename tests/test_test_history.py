"""Tests de persistencia del runner de tests (T-035)."""
import json
import subprocess

from core.testing import RunnerConfig, TestHistoryStore, TestResult, TestRunSummary, TestRunner
from core.testing._pytest_collector import RESULT_MARKER, SUMMARY_MARKER


def _result_line(node_id="tests/test_a.py::test_ok", status="passed"):
    payload = {
        "node_id": node_id,
        "name": "test_ok",
        "status": status,
        "file": "test_a.py",
        "line": 1,
        "duration": 0.01,
        "message": "",
        "longrepr": "",
    }
    return f"{RESULT_MARKER}{json.dumps(payload)}"


def test_runner_config_roundtrip_and_validation():
    config = RunnerConfig.from_dict(
        {
            "python_executable": "/usr/bin/python3",
            "target": "tests/test_a.py",
            "extra_args": ["-k", "smoke", 7, None],
            "timeout": "12.5",
            "max_history": 999,
        }
    )
    assert config.python_executable == "/usr/bin/python3"
    assert config.extra_args == ["-k", "smoke", "7"]
    assert config.timeout == 12.5
    assert config.max_history == 500

    restored = RunnerConfig.from_dict(config.to_dict())
    assert restored == config
    assert RunnerConfig.from_dict([]) == RunnerConfig()


def test_history_store_saves_config_and_trims_runs(tmp_path):
    store = TestHistoryStore(tmp_path / ".nano" / "testing")
    store.save_config(RunnerConfig(extra_args=["-q"], max_history=2))

    for index in range(3):
        store.append_run(
            TestRunSummary(
                results=[TestResult(node_id=f"t{index}", status="passed")],
                started_at=index,
                finished_at=index + 1,
            )
        )

    history = store.load_history()
    assert len(history) == 2
    assert history[0]["results"][0]["node_id"] == "t2"
    assert store.load_config().extra_args == ["-q"]
    assert store.load_history(limit=1)[0]["results"][0]["node_id"] == "t2"


def test_summary_from_dict_roundtrip():
    summary = TestRunSummary(
        results=[TestResult(node_id="a", status="passed")],
        exit_code=0,
        started_at=1.0,
        finished_at=2.0,
        output="ok",
        target="tests/test_a.py",
    )
    restored = TestRunSummary.from_dict(summary.to_dict())
    assert restored.target == "tests/test_a.py"
    assert restored.output == "ok"
    assert restored.passed == 1


def test_runner_uses_config_and_records_sync_run(tmp_path, monkeypatch):
    runner = TestRunner(
        root_dir=str(tmp_path),
        history_dir=str(tmp_path / ".nano" / "testing"),
    )
    runner.update_config(
        target="tests/test_a.py",
        extra_args=["-k", "smoke"],
        timeout=30.0,
    )

    captured = {}

    def fake_run(command, **kwargs):
        captured["command"] = command
        captured["timeout"] = kwargs.get("timeout")
        return subprocess.CompletedProcess(
            command,
            0,
            stdout=f"{_result_line()}\n{SUMMARY_MARKER}{{\"exit_code\": 0}}\n",
            stderr="",
        )

    monkeypatch.setattr("core.testing.test_runner.subprocess.run", fake_run)

    summary = runner.run()
    assert captured["command"][-3:] == ["tests/test_a.py", "-k", "smoke"]
    assert captured["timeout"] == 30.0
    assert summary.target == "tests/test_a.py"
    assert summary.passed == 1

    history = runner.history.load_history()
    assert len(history) == 1
    assert history[0]["target"] == "tests/test_a.py"


def test_runner_records_async_run(tmp_path, monkeypatch):
    runner = TestRunner(
        root_dir=str(tmp_path),
        history_dir=str(tmp_path / ".nano" / "testing"),
    )

    class FakeProcess:
        stdout = iter([_result_line(status="failed"), f"{SUMMARY_MARKER}{{\"exit_code\": 1}}\n"])

        def wait(self, timeout=None):
            return 1

        def terminate(self):
            pass

    monkeypatch.setattr(
        "core.testing.test_runner.subprocess.Popen",
        lambda *args, **kwargs: FakeProcess(),
    )

    assert runner.run_async("tests/test_fail.py") is True
    runner._thread.join(timeout=5)

    history = runner.history.load_history()
    assert len(history) == 1
    assert history[0]["target"] == "tests/test_fail.py"
    assert history[0]["counts"]["failed"] == 1
