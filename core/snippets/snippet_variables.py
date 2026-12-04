"""Variables contextuales para la expansión de snippets."""
from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import Optional

_CLASS_RE = re.compile(
    r"^\s*(?:export\s+|abstract\s+|public\s+|private\s+|protected\s+)*"
    r"(?:class|struct|type)\s+(?P<name>[A-Za-z_]\w*)",
    re.MULTILINE,
)
_FUNCTION_RE = re.compile(
    r"^\s*(?:export\s+|default\s+|public\s+|private\s+|protected\s+|static\s+|async\s+)*"
    r"(?:function\s+(?P<js>[A-Za-z_]\w*)"
    r"|func\s+(?P<go>[A-Za-z_]\w*)"
    r"|fn\s+(?P<rust>[A-Za-z_]\w*)"
    r"|(?:const|let|var)\s+(?P<arrow>[A-Za-z_]\w*)\s*=)",
    re.MULTILINE,
)


def _line_at(code: str, line_number: int) -> str:
    lines = code.splitlines()
    if 1 <= line_number <= len(lines):
        return lines[line_number - 1]
    return ""


def _line_of_offset(code: str, offset: int) -> int:
    return code.count("\n", 0, offset) + 1


def _python_scope(code: str, line_number: int) -> tuple[str, str]:
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return "", ""

    class_name = ""
    function_name = ""

    def visit(node: ast.AST, current_class: str, current_function: str) -> None:
        nonlocal class_name, function_name
        for child in ast.iter_child_nodes(node):
            if isinstance(child, ast.ClassDef):
                end = getattr(child, "end_lineno", child.lineno)
                if child.lineno <= line_number <= end:
                    current_class = child.name
                    class_name = current_class
                visit(child, current_class, current_function)
            elif isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                end = getattr(child, "end_lineno", child.lineno)
                if child.lineno <= line_number <= end:
                    current_function = child.name
                    function_name = current_function
                visit(child, current_class, current_function)
            else:
                visit(child, current_class, current_function)

    visit(tree, class_name, function_name)
    return class_name, function_name


def _generic_scope(code: str, line_number: int) -> tuple[str, str]:
    class_name = ""
    function_name = ""

    for match in _CLASS_RE.finditer(code):
        match_line = _line_of_offset(code, match.start())
        if match_line <= line_number:
            class_name = match.group("name")

    for match in _FUNCTION_RE.finditer(code):
        match_line = _line_of_offset(code, match.start())
        if match_line <= line_number:
            function_name = next(
                (group for group in match.groupdict().values() if group),
                "",
            )

    return class_name, function_name


def _detect_scope(
    code: str,
    line_number: int,
    file_path: Optional[str],
) -> tuple[str, str]:
    suffix = Path(file_path).suffix.lower() if file_path else ""
    if suffix == ".py":
        return _python_scope(code, line_number)
    return _generic_scope(code, line_number)


def build_snippet_context(
    file_path: Optional[str] = None,
    code: str = "",
    cursor_line: int = 1,
    selected_text: str = "",
) -> dict[str, str]:
    variables: dict[str, str] = {}

    if file_path:
        path = Path(file_path)
        variables.update(
            {
                "TM_FILENAME": path.name,
                "TM_FILENAME_BASE": path.stem,
                "TM_DIRECTORY": str(path.parent),
                "TM_FILEPATH": str(path.resolve()),
                "TM_EXTENSION": path.suffix.lstrip("."),
            }
        )

    variables["TM_CURRENT_LINE"] = _line_at(code, cursor_line)
    variables["TM_LINE_NUMBER"] = str(cursor_line)
    variables["TM_SELECTED_TEXT"] = selected_text or ""

    class_name, function_name = _detect_scope(code, cursor_line, file_path)
    variables["TM_CLASS"] = class_name
    variables["TM_FUNCTION"] = function_name
    variables["CLASS_NAME"] = class_name
    variables["FUNCTION_NAME"] = function_name

    return variables
