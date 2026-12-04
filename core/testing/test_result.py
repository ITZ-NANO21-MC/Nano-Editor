"""TestResult: data model for the test execution results.

Decoupled from pytest and from the UI so it can be unit-tested and reused by
the Test Explorer panel.
"""
from dataclasses import dataclass, field
from typing import Dict, List

PASSED = "passed"
FAILED = "failed"
ERROR = "error"
SKIPPED = "skipped"
XFAILED = "xfailed"
XPASSED = "xpassed"

ALL_STATUSES = (PASSED, FAILED, ERROR, SKIPPED, XFAILED, XPASSED)


@dataclass
class TestResult:
    """The outcome of a single test."""

    node_id: str
    name: str = ""
    status: str = PASSED
    file: str = ""
    line: int = 0
    duration: float = 0.0
    message: str = ""
    longrepr: str = ""

    @property
    def is_failure(self) -> bool:
        """Whether the test failed or errored."""
        return self.status in (FAILED, ERROR)

    @property
    def is_passed(self) -> bool:
        return self.status == PASSED

    @property
    def is_skipped(self) -> bool:
        return self.status == SKIPPED

    def to_dict(self) -> dict:
        return {
            "node_id": self.node_id,
            "name": self.name,
            "status": self.status,
            "file": self.file,
            "line": self.line,
            "duration": self.duration,
            "message": self.message,
            "longrepr": self.longrepr,
        }

    @staticmethod
    def from_dict(data: dict) -> "TestResult":
        return TestResult(
            node_id=str(data.get("node_id", "")),
            name=str(data.get("name", "")),
            status=str(data.get("status", PASSED)),
            file=str(data.get("file", "")),
            line=int(data.get("line", 0) or 0),
            duration=float(data.get("duration", 0.0) or 0.0),
            message=str(data.get("message", "")),
            longrepr=str(data.get("longrepr", "")),
        )


@dataclass
class TestRunSummary:
    """The aggregated outcome of a whole test run."""

    results: List[TestResult] = field(default_factory=list)
    exit_code: int = 0
    started_at: float = 0.0
    finished_at: float = 0.0
    output: str = ""
    target: str = ""

    @property
    def duration(self) -> float:
        return max(0.0, self.finished_at - self.started_at)

    def counts(self) -> Dict[str, int]:
        """Number of tests per status."""
        counts = {status: 0 for status in ALL_STATUSES}
        for result in self.results:
            counts[result.status] = counts.get(result.status, 0) + 1
        return counts

    @property
    def total(self) -> int:
        return len(self.results)

    @property
    def passed(self) -> int:
        return self.counts()[PASSED]

    @property
    def failed(self) -> int:
        return self.counts()[FAILED] + self.counts()[ERROR]

    @property
    def skipped(self) -> int:
        return self.counts()[SKIPPED]

    @property
    def success(self) -> bool:
        return self.failed == 0

    def to_dict(self) -> dict:
        return {
            "results": [r.to_dict() for r in self.results],
            "exit_code": self.exit_code,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "counts": self.counts(),
            "output": self.output,
            "target": self.target,
        }

    @staticmethod
    def from_dict(data: dict) -> "TestRunSummary":
        return TestRunSummary(
            results=[TestResult.from_dict(item) for item in data.get("results", []) if isinstance(item, dict)],
            exit_code=int(data.get("exit_code", 0) or 0),
            started_at=float(data.get("started_at", 0.0) or 0.0),
            finished_at=float(data.get("finished_at", 0.0) or 0.0),
            output=str(data.get("output", "")),
            target=str(data.get("target", "")),
        )
