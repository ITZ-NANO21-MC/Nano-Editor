"""Validación estática y acceso de sólo lectura para plugins."""
from __future__ import annotations

import ast
from pathlib import Path
from typing import List

FORBIDDEN_MODULES = {
    "subprocess",
    "socket",
    "urllib",
    "http",
    "requests",
    "ftplib",
    "smtplib",
    "telnetlib",
    "shutil",
    "tempfile",
}
FORBIDDEN_CALLS = {"open", "exec", "eval", "__import__", "compile", "input"}
FORBIDDEN_ATTR_CALLS = {
    "os.system",
    "os.popen",
    "os.execv",
    "os.execl",
    "os.spawnl",
    "os.spawnv",
    "os.remove",
    "os.unlink",
    "os.rmdir",
    "os.removedirs",
    "os.mkdir",
    "os.makedirs",
    "os.rename",
    "os.replace",
    "os.chmod",
    "os.chown",
    "os.kill",
    "Path.write_text",
    "Path.write_bytes",
    "Path.unlink",
    "Path.mkdir",
    "Path.rmdir",
    "Path.rename",
    "Path.replace",
}
FORBIDDEN_ATTR_ACCESS = {"os.environ", "os.environb"}


def _dotted_name(node: ast.AST) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Call):
        return _dotted_name(node.func)
    if isinstance(node, ast.Attribute):
        base = _dotted_name(node.value)
        return f"{base}.{node.attr}" if base else node.attr
    return ""


class _SandboxVisitor(ast.NodeVisitor):
    def __init__(self) -> None:
        self.violations: List[str] = []

    def visit_Import(self, node: ast.Import) -> None:
        for alias in node.names:
            root = alias.name.split(".", 1)[0]
            if root in FORBIDDEN_MODULES:
                self.violations.append(f"import '{alias.name}' no permitido")
        self.generic_visit(node)

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        root = (node.module or "").split(".", 1)[0]
        if root in FORBIDDEN_MODULES:
            self.violations.append(f"import desde '{node.module}' no permitido")
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:
        name = _dotted_name(node.func)
        if isinstance(node.func, ast.Name) and node.func.id in FORBIDDEN_CALLS:
            self.violations.append(f"llamada a '{node.func.id}' no permitida")
        elif name in FORBIDDEN_ATTR_CALLS:
            self.violations.append(f"llamada a '{name}' no permitida")
        self.generic_visit(node)

    def visit_Attribute(self, node: ast.Attribute) -> None:
        name = _dotted_name(node)
        if name in FORBIDDEN_ATTR_ACCESS:
            self.violations.append(f"acceso a '{name}' no permitido")
        self.generic_visit(node)


def validate_plugin_source(source: str) -> List[str]:
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        return [f"sintaxis inválida: {exc.msg}"]
    visitor = _SandboxVisitor()
    visitor.visit(tree)
    return sorted(set(visitor.violations))


def read_workspace_file(workspace_root: str, relative_path: str) -> str:
    root = Path(workspace_root).resolve()
    target = (root / relative_path).resolve()
    if target != root and root not in target.parents:
        raise PermissionError("El plugin sólo puede leer archivos del workspace")
    if not target.is_file():
        raise FileNotFoundError(f"No existe el archivo: {relative_path}")
    return target.read_text(encoding="utf-8")
