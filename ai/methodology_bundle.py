"""Bundle de metodología SDD copiable a cada workspace."""
from __future__ import annotations

import shutil
from pathlib import Path
from typing import Dict, List, Optional, Union

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_BUNDLE_DIR = REPO_ROOT / ".opencode"
WORKSPACE_BUNDLE_RELATIVE = Path(".nano") / "opencode"


def workspace_bundle_dir(workspace_root: Union[str, Path]) -> Path:
    return Path(workspace_root) / WORKSPACE_BUNDLE_RELATIVE


def default_bundle_files() -> List[Path]:
    if not DEFAULT_BUNDLE_DIR.exists():
        return []
    return sorted(
        path.relative_to(DEFAULT_BUNDLE_DIR)
        for path in DEFAULT_BUNDLE_DIR.rglob("*.md")
        if path.is_file()
    )


def install_bundle(
    workspace_root: Union[str, Path],
    overwrite: bool = False,
    names: Optional[List[str]] = None,
) -> Dict[str, List[str]]:
    """Copia los ficheros por defecto al workspace sin sobrescribir ediciones."""
    destination_root = workspace_bundle_dir(workspace_root)
    selected = default_bundle_files()
    if names is not None:
        selected = [item for item in selected if str(item) in set(names)]

    result: Dict[str, List[str]] = {"copied": [], "skipped": [], "errors": []}
    for relative in selected:
        source = DEFAULT_BUNDLE_DIR / relative
        destination = destination_root / relative
        name = str(relative)
        if destination.exists() and not overwrite:
            result["skipped"].append(name)
            continue
        try:
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, destination)
            result["copied"].append(name)
        except OSError:
            result["errors"].append(name)
    return result
