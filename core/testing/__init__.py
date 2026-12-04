"""Testing module - test discovery and execution for NanoEditor."""
from core.testing.coverage import CoverageData, CoverageReader
from core.testing.test_result import (
    ALL_STATUSES,
    ERROR,
    FAILED,
    PASSED,
    SKIPPED,
    XFAILED,
    XPASSED,
    TestResult,
    TestRunSummary,
)
from core.testing.test_history import RunnerConfig, TestHistoryStore
from core.testing.test_runner import DiscoveredTest, TestRunner, discover_tests

__all__ = [
    "ALL_STATUSES",
    "ERROR",
    "FAILED",
    "PASSED",
    "SKIPPED",
    "XFAILED",
    "XPASSED",
    "TestResult",
    "TestRunSummary",
    "RunnerConfig",
    "TestHistoryStore",
    "DiscoveredTest",
    "TestRunner",
    "discover_tests",
    "CoverageData",
    "CoverageReader",
]
