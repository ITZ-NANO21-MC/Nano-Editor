"""API pública para plugins de NanoEditor."""
from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from event_bus import event_bus as global_event_bus


@dataclass(frozen=True)
class PluginMetadata:
    """Datos declarativos de un plugin."""

    name: str
    version: str = "1.0.0"
    description: str = ""
    author: str = ""
    dependencies: tuple[str, ...] = field(default_factory=tuple)
    provides: tuple[str, ...] = field(default_factory=tuple)


@dataclass
class PluginContext:
    """Servicios expuestos por la aplicación al plugin."""

    app: Any = None
    event_bus: Any = None
    workspace_root: str = ""

    def __post_init__(self):
        if self.event_bus is None:
            self.event_bus = global_event_bus

    def read_workspace_file(self, relative_path: str) -> str:
        """Leer un archivo del workspace con acceso de sólo lectura."""
        from plugins.plugin_sandbox import read_workspace_file

        return read_workspace_file(self.workspace_root, relative_path)


class Plugin(ABC):
    """Clase base que deben implementar los plugins."""

    metadata: PluginMetadata

    def __init__(self, context: PluginContext | None = None):
        self.context = context or PluginContext()
        self.enabled = False

    @abstractmethod
    def activate(self) -> None:
        """Inicializar el plugin."""

    def deactivate(self) -> None:
        """Liberar los recursos del plugin."""

    def commands(self) -> dict[str, Callable]:
        """Comandos que el plugin aporta a la interfaz."""
        return {}

    def hooks(self) -> dict[str, Callable]:
        """Callbacks de eventos que el plugin quiere observar."""
        return {}

    def providers(self) -> dict[str, Any]:
        """Proveedores ofrecidos a otros plugins."""
        return {}
