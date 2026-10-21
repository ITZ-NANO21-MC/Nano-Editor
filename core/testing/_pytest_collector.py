"""Pytest collector executed as a subprocess by :mod:`core.testing.test_runner`.

Usage::

    python -m core.testing._pytest_collector [pytest arguments]

Each test result is printed as a single JSON line prefixed with
``__NANO_TEST_RESULT__`` so the parent process can stream them live, and the
run finishes with a ``__NANO_TEST_SUMMARY__`` line holding the whole payload.
"""
import json
import sys

import pytest

RESULT_MARKER = "__NANO_TEST_RESULT__"
SUMMARY_MARKER = "__NANO_TEST_SUMMARY__"


class Collector:
    """Pytest plugin that records the outcome of every test."""

    def __init__(self):
        self.results = []

    def pytest_runtest_logreport(self, report):
        entry = {
            "node_id": report.nodeid,
            "name": report.nodeid.split("::")[-1],
            "status": "passed",
            "file": str(getattr(report, "fspath", "") or report.path),
            "line": int(report.location[1]) if report.location else 0,
            "duration": 0.0,
            "message": "",
            "longrepr": "",
        }

        if report.when == "setup":
            if report.outcome == "failed":
                entry["status"] = "error"
                entry["longrepr"] = str(report.longrepr or "")
            elif report.outcome == "skipped":
                entry["status"] = "skipped"
        elif report.when == "call":
            entry["status"] = report.outcome
            entry["duration"] = float(report.duration)
            if report.outcome in ("failed", "error"):
                entry["longrepr"] = str(report.longrepr or "")
                entry["message"] = str(getattr(report, "longrepr", ""))[:500]
        elif report.when == "teardown":
            entry["duration"] = float(report.duration)
            if report.outcome == "failed" and entry["status"] == "passed":
                entry["status"] = "error"
                entry["longrepr"] = str(report.longrepr or "")

        sys.stdout.write(RESULT_MARKER + json.dumps(entry) + "\n")
        sys.stdout.flush()
        self.results.append(entry)


def main(argv=None) -> int:
    """Run pytest with the collector plugin and print the summary payload."""
    args = list(sys.argv[1:] if argv is None else argv)
    collector = Collector()
    exit_code = pytest.main(args, plugins=[collector])
    payload = {"exit_code": int(exit_code), "results": collector.results}
    sys.stdout.write(SUMMARY_MARKER + json.dumps(payload) + "\n")
    sys.stdout.flush()
    return int(exit_code)


if __name__ == "__main__":
    sys.exit(main())
