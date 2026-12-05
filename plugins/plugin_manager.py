"""Descubrimiento, carga y ciclo de vida de los plugins."""
import importlib.util
import inspect
import json
import os
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from logger import logger
from plugins.plugin_api import Plugin, PluginContext
from plugins.plugin_sandbox import validate_plugin_source

SKIP_FILES = {"__init__.py", "plugin_api.py", "plugin_manager.py", "theme_importer.py"}


class PluginError(Exception):
    """Error de carga, dependencias o conflictos entre plugins."""


@dataclass
class PluginRecord:
    """Plugin cargado y la huella de su fichero."""

    plugin: Plugin
    path: str
    fingerprint: tuple


class PluginManager:
    """Gestiona plugins de un directorio de workspace."""

    def __init__(
        self,
        plugins_dir: str,
        state_path: str | None = None,
        event_bus: Any = None,
        app: Any = None,
        workspace_root: str = "",
    ):
        self.plugins_dir = os.path.abspath(plugins_dir)
        self.state_path = state_path or os.path.join(
            os.path.dirname(self.plugins_dir), "plugins.json"
        )
        self.event_bus = event_bus
        self.workspace_root = workspace_root or os.path.dirname(self.plugins_dir)
        self.app = app
        self._records: dict[str, PluginRecord] = {}
        self._state: dict[str, bool] = {}
        self._load_state()

    def _load_state(self) -> None:
        try:
            with open(self.state_path, encoding="utf-8") as handle:
                data = json.load(handle)
            if isinstance(data, dict):
                self._state = {str(k): bool(v) for k, v in data.items()}
        except (OSError, ValueError):
            self._state = {}

    def _save_state(self) -> None:
        try:
            os.makedirs(os.path.dirname(self.state_path), exist_ok=True)
            with open(self.state_path, "w", encoding="utf-8") as handle:
                json.dump(self._state, handle, indent=2, ensure_ascii=False)
        except OSError as exc:
            logger.error(f"No se pudo guardar el estado de plugins: {exc}")

    def _emit(self, event: str, payload: Any = None) -> None:
        if self.event_bus is not None:
            self.event_bus.emit(event, payload)

    @staticmethod
    def _fingerprint(path: str) -> tuple:
        stat = os.stat(path)
        return stat.st_mtime, stat.st_size

    def _plugin_files(self) -> list[str]:
        if not os.path.isdir(self.plugins_dir):
            return []
        return [
            os.path.join(self.plugins_dir, name)
            for name in sorted(os.listdir(self.plugins_dir))
            if name.endswith(".py") and name not in SKIP_FILES and not name.startswith("_")
        ]

    def _load_module(self, path: str):
        with open(path, encoding="utf-8") as handle:
            source = handle.read()
        violations = validate_plugin_source(source)
        if violations:
            raise PluginError(
                f"Plugin '{path}' bloqueado por sandbox: " + "; ".join(violations)
            )
        module_name = f"nano_plugin_{os.path.splitext(os.path.basename(path))[0]}"
        spec = importlib.util.spec_from_file_location(module_name, path)
        if spec is None or spec.loader is None:
            raise PluginError(f"No se pudo crear el spec de '{path}'")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def discover(self) -> list[Plugin]:
        """Cargar las clases `Plugin` de los ficheros del directorio."""
        found: list[Plugin] = []
        seen = set()
        context = PluginContext(
            app=self.app, event_bus=self.event_bus, workspace_root=self.workspace_root
        )
        for path in self._plugin_files():
            try:
                module = self._load_module(path)
            except Exception as exc:
                logger.error(f"Plugin '{path}' no cargado: {exc}")
                continue
            for _, cls in inspect.getmembers(module, inspect.isclass):
                if not issubclass(cls, Plugin) or cls is Plugin:
                    continue
                if cls.__module__ != module.__name__ or not hasattr(cls, "metadata"):
                    continue
                metadata = cls.metadata
                if not metadata.name or metadata.name in seen:
                    raise PluginError(f"Nombre de plugin duplicado: '{metadata.name}'")
                seen.add(metadata.name)
                found.append(cls(context))
        return found

    def _resolve_order(self, plugins: list[Plugin]) -> list[Plugin]:
        by_name = {plugin.metadata.name: plugin for plugin in plugins}
        providers: dict[str, str] = {}
        for plugin in plugins:
            for provider in plugin.metadata.provides:
                if provider in providers:
                    raise PluginError(
                        f"Conflicto de proveedor '{provider}': "
                        f"{providers[provider]} y {plugin.metadata.name}"
                    )
                providers[provider] = plugin.metadata.name

        resolved: list[Plugin] = []
        pending = list(plugins)
        while pending:
            ready = [
                plugin for plugin in pending
                if all(dep in by_name for dep in plugin.metadata.dependencies)
            ]
            if not ready:
                names = ", ".join(plugin.metadata.name for plugin in pending)
                raise PluginError(f"Dependencias incumplidas o ciclo en: {names}")
            for plugin in ready:
                if plugin not in resolved:
                    resolved.append(plugin)
                    pending.remove(plugin)
        return resolved

    def load_all(self) -> list[Plugin]:
        """Descubrir, ordenar y activar los plugins habilitados."""
        self.unload_all()
        try:
            ordered = self._resolve_order(self.discover())
        except PluginError as exc:
            logger.error(f"Plugins no cargados: {exc}")
            return []
        for plugin in ordered:
            enabled = self._state.get(plugin.metadata.name, True)
            path = next(
                (p for p in self._plugin_files()
                 if os.path.splitext(os.path.basename(p))[0]
                 == plugin.__class__.__module__.replace("nano_plugin_", "")),
                "",
            )
            self._records[plugin.metadata.name] = PluginRecord(
                plugin=plugin,
                path=path,
                fingerprint=self._fingerprint(path) if path else (0, 0),
            )
            self._emit("plugin_loaded", plugin.metadata.to_dict() if hasattr(
                plugin.metadata, "to_dict") else vars(plugin.metadata))
            if enabled:
                plugin.enabled = True
                try:
                    plugin.activate()
                except Exception as exc:
                    plugin.enabled = False
                    logger.error(f"Error activando plugin '{plugin.metadata.name}': {exc}")
                else:
                    self._emit("plugin_enabled", plugin.metadata.name)
        return [record.plugin for record in self._records.values()]

    def unload_all(self) -> None:
        for name in list(self._records):
            self.unload(name)

    def unload(self, name: str) -> bool:
        record = self._records.pop(name, None)
        if record is None:
            return False
        if record.plugin.enabled:
            try:
                record.plugin.deactivate()
            except Exception as exc:
                logger.error(f"Error desactivando plugin '{name}': {exc}")
        record.plugin.enabled = False
        self._emit("plugin_unloaded", name)
        return True

    def enable(self, name: str) -> bool:
        record = self._records.get(name)
        if record is None or record.plugin.enabled:
            return False
        try:
            record.plugin.activate()
        except Exception as exc:
            logger.error(f"Error activando plugin '{name}': {exc}")
            return False
        record.plugin.enabled = True
        self._state[name] = True
        self._save_state()
        self._emit("plugin_enabled", name)
        return True

    def disable(self, name: str) -> bool:
        record = self._records.get(name)
        if record is None or not record.plugin.enabled:
            return False
        try:
            record.plugin.deactivate()
        except Exception as exc:
            logger.error(f"Error desactivando plugin '{name}': {exc}")
        record.plugin.enabled = False
        self._state[name] = False
        self._save_state()
        self._emit("plugin_disabled", name)
        return True

    def reload(self, name: str) -> bool:
        record = self._records.get(name)
        if record is None:
            return False
        was_enabled = record.plugin.enabled
        self.unload(name)
        self.load_all()
        if was_enabled and not self.is_enabled(name):
            self.enable(name)
        self._emit("plugin_reloaded", name)
        return True

    def poll(self) -> list[str]:
        """Detectar cambios en los ficheros y recargar los plugins afectados."""
        changed: list[str] = []
        current = {os.path.basename(path): path for path in self._plugin_files()}
        for record in list(self._records.values()):
            filename = os.path.basename(record.path)
            path = current.get(filename)
            if path is None:
                changed.append(record.plugin.metadata.name)
                continue
            if self._fingerprint(path) != record.fingerprint:
                changed.append(record.plugin.metadata.name)
        if not changed and set(current) == {
            os.path.basename(record.path) for record in self._records.values()
        }:
            return []
        self.load_all()
        self._emit("plugins_reloaded", changed)
        return changed

    def is_enabled(self, name: str) -> bool:
        record = self._records.get(name)
        return bool(record and record.plugin.enabled)

    def get_commands(self) -> dict[str, Callable]:
        commands: dict[str, Callable] = {}
        for record in self._records.values():
            if record.plugin.enabled:
                commands.update(record.plugin.commands())
        return commands

    def get_hooks(self, event: str) -> list[Callable]:
        hooks = []
        for record in self._records.values():
            if record.plugin.enabled:
                callback = record.plugin.hooks().get(event)
                if callback is not None:
                    hooks.append(callback)
        return hooks

    def get_providers(self) -> dict[str, Any]:
        providers: dict[str, Any] = {}
        for record in self._records.values():
            if record.plugin.enabled:
                providers.update(record.plugin.providers())
        return providers

    def list_plugins(self) -> list[dict]:
        return [
            {
                "name": record.plugin.metadata.name,
                "version": record.plugin.metadata.version,
                "description": record.plugin.metadata.description,
                "enabled": record.plugin.enabled,
            }
            for record in self._records.values()
        ]
