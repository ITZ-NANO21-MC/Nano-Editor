"""Cliente de IA delgado que delega en un backend lazy."""
from __future__ import annotations

import weakref
from typing import Callable, Generator, Optional

import litellm

from ai.backend import Backend, get_backend, is_opencode_backend, reset_backends
from config import config
from event_bus import Events, event_bus
from logger import logger

_CLIENTS = weakref.WeakSet()
_ROLE_KEYS = {
    "agent": "AGENT_BACKEND",
    "assistant": "ASSISTANT_BACKEND",
    "terminal": "TERMINAL_BACKEND",
    "autocomplete": "AUTOCOMPLETE_BACKEND",
    "snippet": "SNIPPET_BACKEND",
}


def _on_backend_changed(name=None) -> None:
    reset_backends()
    for client in list(_CLIENTS):
        client._backend = None
    logger.info(f"Backend de IA activo: {name or config.get('AI_BACKEND', 'litellm')}")


event_bus.subscribe(Events.AI_BACKEND_CHANGED, _on_backend_changed)


class AIClient:
    """API estable de NanoEditor sobre el backend configurado."""

    def __init__(self, backend: Optional[Backend] = None) -> None:
        self.timeout: int = config.get_int("AI_TIMEOUT", 60)
        self._backend: Optional[Backend] = backend
        _CLIENTS.add(self)

    @property
    def backend(self) -> Backend:
        if self._backend is None:
            try:
                self._backend = get_backend()
            except ValueError as error:
                logger.warning(f"{error}; usando backend litellm")
                self._backend = get_backend("litellm")
        return self._backend

    def backend_for(self, role: str) -> "AIClient":
        """Cliente para una función concreta, con override por configuración."""
        key = _ROLE_KEYS.get(str(role or ""), "")
        name = (config.get(key, "") if key else "") or config.get("AI_BACKEND", "litellm")
        name = str(name or "litellm").strip().lower()
        if is_opencode_backend(name) and role != "agent":
            return AIClient(backend=get_backend("opencode-cli"))
        try:
            return AIClient(backend=get_backend(name))
        except ValueError:
            return AIClient(backend=get_backend("litellm"))

    def for_assistance(self) -> "AIClient":
        """Cliente para funciones de texto."""
        return self.backend_for("assistant")

    def use_backend(self, name: str) -> None:
        key = str(name or "litellm").strip().lower()
        config.set("AI_BACKEND", key)
        self._backend = None
        event_bus.emit(Events.AI_BACKEND_CHANGED, key)

    def _fallback_to_litellm(self, reason: str) -> None:
        logger.warning(f"Fallback a litellm: {reason}")
        self._backend = get_backend("litellm")

    def _run(self, method: str, *args, **kwargs):
        backend = self.backend
        try:
            return getattr(backend, method)(*args, **kwargs)
        except Exception as error:
            if backend.name == "litellm":
                raise
            chain = ("opencode", "opencode-cli", "opencode-sdk")
            if backend.name in chain:
                index = chain.index(backend.name)
                for name in chain[index + 1:]:
                    try:
                        candidate = get_backend(name)
                    except Exception as candidate_error:
                        logger.warning(f"Backend {name} no disponible: {candidate_error}")
                        continue
                    try:
                        return getattr(candidate, method)(*args, **kwargs)
                    except Exception as candidate_error:
                        logger.warning(f"Backend {name} falló: {candidate_error}")
            self._fallback_to_litellm(str(error))
            return getattr(self.backend, method)(*args, **kwargs)

    def _get_api_key(self, model: str) -> Optional[str]:
        return self.backend._get_api_key(model)

    def _handle_error(self, error: Exception, model: str) -> str:
        return self.backend._handle_error(error, model)

    def generate_content(
        self,
        prompt: str,
        model: str,
        tools: Optional[list] = None,
        callback: Optional[Callable] = None,
    ) -> str:
        backend = self.backend
        result = self._run("generate_content", prompt, model, tools, callback)
        if backend.name != "litellm" and str(result).startswith(("🚫", "⚠️ OpenCode")):
            self._fallback_to_litellm(str(result))
            return self.backend.generate_content(prompt, model, tools, callback)
        return result

    def chat_completion(
        self,
        messages: list,
        model: str,
        tools: Optional[list] = None,
        stream: bool = False,
    ):
        return self._run("chat_completion", messages, model, tools, stream)

    def stream_chat_completion(
        self,
        messages: list,
        model: str,
        tools: Optional[list] = None,
        on_delta: Optional[Callable[[str], None]] = None,
    ):
        return self._run("stream_chat_completion", messages, model, tools, on_delta)

    def stream_content(self, prompt: str, model: str) -> Generator[str, None, None]:
        backend = self.backend
        try:
            yield from backend.stream_content(prompt, model)
        except Exception as error:
            if backend.name == "litellm":
                raise
            self._fallback_to_litellm(str(error))
            yield from self.backend.stream_content(prompt, model)
