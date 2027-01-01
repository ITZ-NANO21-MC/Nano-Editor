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
_ROLE_MODELS = {
    "agent": "AGENT_MODEL",
    "assistant": "ASSISTANT_MODEL",
    "terminal": "TERMINAL_MODEL",
    "autocomplete": "AUTOCOMPLETE_MODEL",
    "snippet": "SNIPPET_MODEL",
}


def litellm_model(model: str) -> str:
    """Modelo seguro para el fallback a LiteLLM (T-126).

    LiteLLM no entiende los nombres ``opencode/…``: pasarlos provoca un
    ``BadRequestError`` que antes acababa insertado como ghost text.
    """
    selected = str(model or "")
    if not selected.startswith("opencode/"):
        return selected
    configured = str(config.get("AI_MODEL", "") or "")
    if configured and not configured.startswith("opencode/"):
        return configured
    return "gemini/gemini-2.0-flash"


def _safe_litellm_args(args: tuple) -> tuple:
    """Sustituye el modelo de los argumentos posicionales del backend."""
    if len(args) > 1 and isinstance(args[1], str):
        return (args[0], litellm_model(args[1])) + tuple(args[2:])
    return args


def _on_backend_changed(name=None) -> None:
    reset_backends()
    for client in list(_CLIENTS):
        if getattr(client, "pinned", False):
            continue
        role = getattr(client, "role", None)
        if role in _ROLE_KEYS:
            # T-127/T-125: un cliente por función no debe re-resolver al
            # backend global cuando cambia otro backend o se restaura sesión.
            key = _ROLE_KEYS[role]
            override = str(config.get(key, "") or "").strip().lower()
            chosen = override or str(config.get("AI_BACKEND", "litellm")).strip().lower()
            if is_opencode_backend(chosen) and role != "agent":
                chosen = "opencode-cli"
            try:
                client._backend = get_backend(chosen)
            except ValueError:
                client._backend = get_backend("litellm")
        else:
            client._backend = None
    logger.info(f"Backend de IA activo: {name or config.get('AI_BACKEND', 'litellm')}")


event_bus.subscribe(Events.AI_BACKEND_CHANGED, _on_backend_changed)


class AIClient:
    """API estable de NanoEditor sobre el backend configurado."""

    def __init__(self, backend: Optional[Backend] = None) -> None:
        self.timeout: int = config.get_int("AI_TIMEOUT", 60)
        self._backend: Optional[Backend] = backend
        self.role: Optional[str] = None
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
            client = AIClient(backend=get_backend("opencode-cli"))
            client.role = str(role)
            return client
        try:
            backend = get_backend(name)
        except ValueError:
            backend = get_backend("litellm")
        client = AIClient(backend=backend)
        client.role = str(role)
        return client

    def resolve_model(self, role: Optional[str] = None) -> str:
        """Modelo coherente con el backend **efectivo** de este cliente (T-125).

        Un override por función (``AUTOCOMPLETE_MODEL``, ``SNIPPET_MODEL``…)
        tiene prioridad; si no existe, se usa el catálogo del backend real
        en lugar de la configuración global a ciegas.
        """
        selected = role or self.role
        key = _ROLE_MODELS.get(str(selected or ""), "")
        override = str(config.get(key, "") or "").strip() if key else ""
        if override:
            return override
        if is_opencode_backend(self.backend.name):
            return str(config.get("OPENCODE_MODEL", "opencode/hy4-flash-free"))
        return str(config.get("AI_MODEL", "gemini/gemini-2.0-flash"))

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
            return getattr(self.backend, method)(*_safe_litellm_args(args), **kwargs)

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
            return self.backend.generate_content(
                prompt, litellm_model(model), tools, callback
            )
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
            yield from self.backend.stream_content(prompt, litellm_model(model))
