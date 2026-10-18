"""VariableInspector: data model for debugger variables.

Parses the output of pdb's `p locals()` / `p globals()` (a Python dict
representation) into structured ``Variable`` objects. Decoupled from the
UI so it can be unit-tested independently.
"""
from dataclasses import dataclass

from logger import logger


@dataclass
class Variable:
    """A single debugger variable."""

    name: str
    value: str
    scope: str = "local"
    type_name: str = "unknown"

    @property
    def is_expandable(self) -> bool:
        """Whether the value looks like a container that can be expanded."""
        if self.type_name in ("list", "dict", "tuple", "set"):
            return True
        return self.value[:1] in ("[", "{", "(")

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "value": self.value,
            "scope": self.scope,
            "type_name": self.type_name,
        }


def _split_top_level(text: str, sep: str = ",") -> list:
    """Split ``text`` on ``sep`` ignoring separators inside quotes/brackets."""
    parts = []
    depth = 0
    quote = None
    current = []
    for ch in text:
        if quote:
            current.append(ch)
            if ch == quote:
                quote = None
            continue
        if ch in ("'", '"'):
            quote = ch
            current.append(ch)
            continue
        if ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
        if ch == sep and depth == 0:
            parts.append("".join(current))
            current = []
            continue
        current.append(ch)
    if current:
        parts.append("".join(current))
    return parts


def _find_top_level_colon(text: str) -> int:
    """Return index of the first top-level ':' or -1."""
    depth = 0
    quote = None
    for i, ch in enumerate(text):
        if quote:
            if ch == quote:
                quote = None
            continue
        if ch in ("'", '"'):
            quote = ch
            continue
        if ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
        elif ch == ":" and depth == 0:
            return i
    return -1


def _guess_type(value: str) -> str:
    """Best-effort type inference from a repr string."""
    v = value.strip()
    if not v:
        return "unknown"
    if v in ("True", "False"):
        return "bool"
    if v == "None":
        return "NoneType"
    if v.startswith(("'", '"')):
        return "str"
    if v.startswith("["):
        return "list"
    if v.startswith("{"):
        return "dict"
    if v.startswith("("):
        return "tuple"
    if v.startswith("set("):
        return "set"
    if v.startswith("b'") or v.startswith('b"'):
        return "bytes"
    try:
        int(v)
        return "int"
    except ValueError:
        pass
    try:
        float(v)
        return "float"
    except ValueError:
        pass
    return "unknown"


class VariableInspector:
    """Tracks debug variables per scope, decoupled from any UI."""

    SCOPES = ("local", "global")

    def __init__(self):
        self._variables: dict = {scope: [] for scope in self.SCOPES}
        self._listeners: list = []

    # ── listeners ───────────────────────────────────────────────
    def add_listener(self, callback) -> None:
        """Register a callback invoked (scope) whenever variables change."""
        self._listeners.append(callback)

    def _notify(self, scope: str) -> None:
        for cb in self._listeners:
            try:
                cb(scope)
            except Exception as e:  # pragma: no cover - defensive
                logger.error(f"Error in VariableInspector listener: {e}")

    # ── data ────────────────────────────────────────────────────
    def set_variables(self, variables: list, scope: str = "local") -> None:
        """Replace the variables of a scope with ``variables``."""
        if scope not in self.SCOPES:
            raise ValueError(f"Unknown scope: {scope}")
        self._variables[scope] = list(variables)
        self._notify(scope)

    def get_variables(self, scope: str = None) -> list:
        """Return variables for a scope (all scopes if ``scope`` is None)."""
        if scope is None:
            return list(self._variables["local"]) + list(self._variables["global"])
        if scope not in self.SCOPES:
            raise ValueError(f"Unknown scope: {scope}")
        return list(self._variables[scope])

    def find(self, name: str, scope: str = None) -> object:
        """Find a variable by name, optionally restricted to a scope."""
        for var in self.get_variables(scope):
            if var.name == name:
                return var
        return None

    def clear(self, scope: str = None) -> None:
        """Clear one or all scopes."""
        scopes = self.SCOPES if scope is None else (scope,)
        for sc in scopes:
            if sc not in self.SCOPES:
                raise ValueError(f"Unknown scope: {sc}")
            self._variables[sc] = []
            self._notify(sc)

    # ── parsing ─────────────────────────────────────────────────
    @staticmethod
    def parse_variables(output: str, scope: str = "local") -> list:
        """Parse a pdb ``p locals()`` dict repr into ``Variable`` objects."""
        if not output:
            return []
        start = output.find("{")
        end = output.rfind("}")
        if start == -1 or end == -1 or end < start:
            return []
        body = output[start + 1:end]

        variables = []
        for chunk in _split_top_level(body):
            chunk = chunk.strip()
            if not chunk:
                continue
            idx = _find_top_level_colon(chunk)
            if idx == -1:
                continue
            name = chunk[:idx].strip().strip("'\"")
            value = chunk[idx + 1:].strip()
            variables.append(
                Variable(
                    name=name,
                    value=value,
                    scope=scope,
                    type_name=_guess_type(value),
                )
            )
        return variables

    def parse_and_set(self, output: str, scope: str = "local") -> list:
        """Parse pdb output and store the resulting variables."""
        variables = self.parse_variables(output, scope)
        self.set_variables(variables, scope)
        return variables
