"""CallStack: manages the debug call stack, decoupled from any UI."""
import re
from dataclasses import dataclass
from logger import logger

_FRAME_RE = re.compile(r"^(.*?)\((\d+)\)(.*)$")


@dataclass
class StackFrame:
    """A single frame of the call stack."""

    index: int
    file_path: str
    line: int
    function: str
    is_current: bool = False

    def to_dict(self) -> dict:
        return {
            "index": self.index,
            "file_path": self.file_path,
            "line": self.line,
            "function": self.function,
            "is_current": self.is_current,
        }


class CallStack:
    """Tracks the call stack parsed from pdb ``where`` output."""

    def __init__(self):
        self._frames: list = []
        self._listeners: list = []

    # ── listeners ───────────────────────────────────────────────
    def add_listener(self, callback) -> None:
        """Register a callback invoked (frames) whenever the stack changes."""
        self._listeners.append(callback)

    def _notify(self) -> None:
        for cb in self._listeners:
            try:
                cb(self.frames)
            except Exception as e:  # pragma: no cover - defensive
                logger.error(f"Error in CallStack listener: {e}")

    # ── data ────────────────────────────────────────────────────
    def set_frames(self, frames: list) -> None:
        self._frames = list(frames)
        self._notify()

    @property
    def frames(self) -> list:
        return list(self._frames)

    def current_frame(self):
        """Return the current (innermost) frame, or None."""
        for frame in self._frames:
            if frame.is_current:
                return frame
        return self._frames[0] if self._frames else None

    def frame_at(self, index: int):
        """Return the frame at a given stack index, or None."""
        for frame in self._frames:
            if frame.index == index:
                return frame
        return None

    def clear(self) -> None:
        self.set_frames([])

    # ── parsing ─────────────────────────────────────────────────
    @staticmethod
    def parse_where(output: str) -> list:
        """Parse pdb ``where``/``w`` output into ``StackFrame`` objects.

        Example input::

            > /path/a.py(15)inner()
            -> print(x)
              /path/a.py(20)outer()
            -> inner()
        """
        if not output:
            return []

        frames = []
        for raw in output.splitlines():
            stripped = raw.strip()
            if not stripped or stripped.startswith("->"):
                continue

            is_current = raw.lstrip().startswith(">")
            clean = stripped[1:].strip() if stripped.startswith(">") else stripped

            match = _FRAME_RE.match(clean)
            if not match:
                continue

            file_path = match.group(1).strip()
            if not file_path:
                continue
            try:
                line_no = int(match.group(2))
            except ValueError:
                continue

            func_part = match.group(3).strip()
            function = func_part.split("(")[0].strip() or "<module>"

            frames.append(
                StackFrame(
                    index=len(frames),
                    file_path=file_path,
                    line=line_no,
                    function=function,
                    is_current=is_current,
                )
            )
        return frames
