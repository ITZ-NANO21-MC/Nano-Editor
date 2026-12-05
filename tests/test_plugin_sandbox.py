"""Tests del sandbox de plugins (T-018)."""
import pytest

from plugins.plugin_api import PluginContext
from plugins.plugin_manager import PluginManager
from plugins.plugin_sandbox import read_workspace_file, validate_plugin_source

SAFE_PLUGIN = """from plugins.plugin_api import Plugin, PluginMetadata

class Safe(Plugin):
    metadata = PluginMetadata(name='safe')

    def activate(self):
        self.context.read_workspace_file('data.txt')
"""


def test_safe_plugin_passes():
    assert validate_plugin_source(SAFE_PLUGIN) == []


@pytest.mark.parametrize(
    "source",
    [
        "import subprocess",
        "from urllib import request",
        "import socket",
        "import requests",
        "open('x.txt', 'w')",
        "import os\nos.system('ls')",
        "import os\nos.environ['SECRET']",
        "from pathlib import Path\nPath('x').write_text('bad')",
    ],
)
def test_unsafe_plugin_is_rejected(source):
    violations = validate_plugin_source(source)
    assert violations


def test_manager_blocks_unsafe_plugin(tmp_path):
    plugins_dir = tmp_path / ".nano" / "plugins"
    plugins_dir.mkdir(parents=True)
    (plugins_dir / "bad.py").write_text(
        "from plugins.plugin_api import Plugin, PluginMetadata\n"
        "import subprocess\n"
        "class Bad(Plugin):\n"
        "    metadata = PluginMetadata(name='bad')\n"
        "    def activate(self):\n"
        "        subprocess.run(['echo', 'x'])\n",
        encoding="utf-8",
    )
    manager = PluginManager(
        str(plugins_dir),
        state_path=str(tmp_path / ".nano" / "plugins.json"),
        workspace_root=str(tmp_path),
    )
    assert manager.load_all() == []
    assert manager.get_commands() == {}


def test_context_reads_only_workspace(tmp_path):
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    (workspace / "data.txt").write_text("contenido", encoding="utf-8")
    outside = tmp_path / "outside.txt"
    outside.write_text("secreto", encoding="utf-8")

    context = PluginContext(workspace_root=str(workspace))
    assert context.read_workspace_file("data.txt") == "contenido"

    with pytest.raises(PermissionError):
        context.read_workspace_file("../outside.txt")
    with pytest.raises(PermissionError):
        read_workspace_file(str(workspace), str(outside))


def test_invalid_syntax_is_rejected():
    violations = validate_plugin_source("class Broken(:")
    assert violations and "sintaxis inválida" in violations[0]
