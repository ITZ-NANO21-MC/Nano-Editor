"""Testing module - test discovery and execution for NanoEditor."""
from core.testing.test_result import (
    ALL_STATUSES,
    ERROR,
    FAILED,
    PASSED,
    SKIPPED,
    TestResult,
    TestRunSummary,
    XFAILED,
    XPASSED,
)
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
    "DiscoveredTest",
    "TestRunner",
    "discover_tests",
]
