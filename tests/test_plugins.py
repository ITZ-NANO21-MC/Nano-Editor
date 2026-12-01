"""Tests T-011/T-012/T-014/T-015/T-017/T-020: núcleo de plugins."""
import os

import pytest

from plugins.plugin_manager import PluginError, PluginManager
from plugins.theme_importer import apply_theme, parse_vscode_theme

PLUGIN_TEMPLATE = """from plugins.plugin_api import Plugin, PluginMetadata

class Demo(Plugin):
    metadata = PluginMetadata(
        name={name!r}, version="1.0.0", description="plugin de prueba",
        dependencies={dependencies!r},
    )

    def activate(self):
        self.context.event_bus.emit("test_activated", self.metadata.name)

    def commands(self):
        return {{"demo.{name}": lambda: "ok"}}
"""


def write_plugin(folder, filename, name, dependencies=()):
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, filename)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(
            PLUGIN_TEMPLATE.format(name=name, dependencies=tuple(dependencies))
        )
    return path


class FakeBus:
    def __init__(self):
        self.events = []

    def emit(self, event, payload=None):
        self.events.append((event, payload))


def make_manager(tmp_path, bus=None):
    plugins_dir = tmp_path / ".nano" / "plugins"
    plugins_dir.mkdir(parents=True, exist_ok=True)
    return PluginManager(
        str(plugins_dir),
        state_path=str(tmp_path / ".nano" / "plugins.json"),
        event_bus=bus,
    )


def test_discover_and_activate(tmp_path):
    write_plugin(str(tmp_path / ".nano" / "plugins"), "demo.py", "demo")
    bus = FakeBus()
    manager = make_manager(tmp_path, bus)
    loaded = manager.load_all()

    assert [plugin.metadata.name for plugin in loaded] == ["demo"]
    assert manager.is_enabled("demo")
    assert "demo.demo" in manager.get_commands()
    loaded_event = next(event for event, _ in bus.events if event == "plugin_loaded")
    assert loaded_event == "plugin_loaded"
    assert any(
        isinstance(payload, dict) and payload.get("name") == "demo"
        for event, payload in bus.events if event == "plugin_loaded"
    )


def test_enable_disable_persists_state(tmp_path):
    folder = str(tmp_path / ".nano" / "plugins")
    write_plugin(folder, "demo.py", "demo")
    manager = make_manager(tmp_path)
    manager.load_all()

    assert manager.disable("demo") is True
    assert manager.is_enabled("demo") is False
    assert manager.get_commands() == {}

    other = make_manager(tmp_path)
    other.load_all()
    assert other.is_enabled("demo") is False


def test_dependency_order(tmp_path):
    folder = str(tmp_path / ".nano" / "plugins")
    write_plugin(folder, "a.py", "alpha")
    write_plugin(folder, "b.py", "beta", dependencies=["alpha"])
    bus = FakeBus()
    manager = make_manager(tmp_path, bus)
    manager.load_all()

    activated = [p for event, p in bus.events if event == "plugin_enabled"]
    assert activated == ["alpha", "beta"]


def test_missing_dependency_is_rejected(tmp_path):
    folder = str(tmp_path / ".nano" / "plugins")
    write_plugin(folder, "b.py", "beta", dependencies=["missing"])
    manager = make_manager(tmp_path)

    with pytest.raises(PluginError):
        manager._resolve_order(manager.discover())


def test_poll_reloads_changed_plugin(tmp_path):
    folder = str(tmp_path / ".nano" / "plugins")
    write_plugin(folder, "demo.py", "demo")
    manager = make_manager(tmp_path)
    manager.load_all()

    assert manager.poll() == []
    write_plugin(folder, "demo.py", "demo")
    assert manager.poll() == ["demo"]
    assert manager.is_enabled("demo")


def test_parse_and_apply_vscode_theme(tmp_path):
    theme_file = tmp_path / "theme.json"
    theme_file.write_text(
        '{"name": "Dark Nano", "colors": {"editor.background": "#0B1120", '
        '"editor.foreground": "#F8FAFC", "statusBar.background": "#06B6D4"}}',
        encoding="utf-8",
    )
    theme = parse_vscode_theme(str(theme_file))

    assert theme.name == "Dark Nano"
    assert theme.colors["background"] == "#0B1120"

    class Widget:
        def __init__(self):
            self.options = {}

        def configure(self, **kwargs):
            self.options.update(kwargs)

    class Tabs:
        text_area = Widget()

    class App:
        tab_manager = Tabs()
        status_bar = Widget()

    app = App()
    assert apply_theme(app, theme) is True
    assert app.tab_manager.text_area.options["bg"] == "#0B1120"
    assert app.status_bar.options["fg_color"] == "#06B6D4"

