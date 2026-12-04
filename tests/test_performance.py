"""Tests de performance del editor (T-034)."""
import subprocess
import sys
import threading
import time
from pathlib import Path
from unittest.mock import MagicMock

from pygments import lex
from pygments.lexers import get_lexer_by_name

from core.async_highlighter import AsyncHighlighter
from core.syntax_highlighter import SyntaxHighlighter

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_core_modules_import_budget():
    code = "import event_bus, logger, config, core.snippets, core.testing"
    start = time.perf_counter()
    result = subprocess.run(
        [sys.executable, "-c", code],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=30,
    )
    elapsed = time.perf_counter() - start

    assert result.returncode == 0, result.stderr
    assert elapsed < 8, f"import de núcleo tardó {elapsed:.2f}s"


def test_large_file_lexing_budget():
    text = "".join(
        f"def function_{index}(value):\n    return value + {index}\n"
        for index in range(25000)
    )
    lexer = get_lexer_by_name("python")

    start = time.perf_counter()
    merged = []
    generator = lex(text, lexer)
    try:
        current_token, current_value = next(generator)
        for token, value in generator:
            if token == current_token:
                current_value += value
            else:
                merged.append((current_token, current_value))
                current_token, current_value = token, value
        merged.append((current_token, current_value))
    except StopIteration:
        pass
    elapsed = time.perf_counter() - start

    assert len(text) > 800000
    assert merged
    assert elapsed < 12, f"lexing de archivo grande tardó {elapsed:.2f}s"


def test_async_highlighter_schedules_without_blocking():
    highlighter = AsyncHighlighter(delay_ms=40)
    completed = threading.Event()
    received = []

    def callback(tokens):
        received.append(tokens)
        completed.set()

    text = "\n".join(f"x_{index} = {index}" for index in range(200))
    start = time.perf_counter()
    highlighter.highlight_async(text, "large.py", callback)
    scheduling_time = time.perf_counter() - start

    assert scheduling_time < 0.2, f"scheduling tardó {scheduling_time:.3f}s"
    assert completed.wait(timeout=5)
    assert received and isinstance(received[0], list)
    highlighter.cancel()


def test_highlight_skips_oversized_content(tmp_path):
    widget = MagicMock()
    widget.get.return_value = "x" * 100001
    highlighter = SyntaxHighlighter(widget)
    highlighter.clear_highlighting = MagicMock()

    highlighter.highlight(str(tmp_path / "big.py"), debounce=False)

    highlighter.clear_highlighting.assert_not_called()
