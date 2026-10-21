"""FrameArgs: infers the arguments of a stack frame.

pdb's ``where`` output does not include the arguments of each frame, so the
parameter names of the enclosing function are recovered from the source file
(AST) and matched against the locals captured for the paused frame.

The module is decoupled from the UI so it can be unit-tested independently.
"""
import ast
from typing import Dict, List, Optional

from logger import logger


def function_parameters(file_path: str, line: int) -> List[str]:
    """Return the parameter names of the function enclosing ``line``.

    Returns an empty list when the source cannot be read or the line is not
    inside a function definition.
    """
    if not file_path or not line:
        return []

    try:
        with open(file_path, "r", encoding="utf-8") as fh:
            source = fh.read()
        tree = ast.parse(source, filename=file_path)
    except (OSError, SyntaxError, ValueError) as e:
        logger.debug(f"Cannot parse '{file_path}' for frame arguments: {e}")
        return []

    best: Optional[ast.FunctionDef] = None
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        end_lineno = getattr(node, "end_lineno", None) or node.lineno
        if node.lineno <= line <= end_lineno:
            if best is None or node.lineno > best.lineno:
                best = node

    if best is None:
        return []

    args = best.args
    names = [a.arg for a in list(getattr(args, "posonlyargs", [])) + list(args.args) + list(args.kwonlyargs)]
    if args.vararg:
        names.append("*" + args.vararg.arg)
    if args.kwarg:
        names.append("**" + args.kwarg.arg)
    return names


def resolve_arguments(file_path: str, line: int, locals_map: Dict[str, str]) -> Dict[str, str]:
    """Return the arguments of the frame at ``line`` and their values.

    ``locals_map`` maps variable names to their repr (as captured from pdb).
    Only the parameters of the enclosing function are returned.
    """
    parameters = function_parameters(file_path, line)
    if not parameters:
        return {}

    resolved: Dict[str, str] = {}
    for name in parameters:
        clean = name.lstrip("*")
        if clean in locals_map:
            resolved[name] = locals_map[clean]
    return resolved


def format_arguments(arguments: Dict[str, str]) -> str:
    """Format resolved arguments as ``name=value, other=value``."""
    if not arguments:
        return ""
    return ", ".join(f"{name}={value}" for name, value in arguments.items())
