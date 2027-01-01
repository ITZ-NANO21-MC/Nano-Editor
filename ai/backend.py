"""Contrato de backend de IA y factories lazy."""
from __future__ import annotations

import importlib
from abc import ABC, abstractmethod
from types import SimpleNamespace
from typing import Callable, Dict, Generator, Optional

import litellm

from config import config
from logger import logger


class Backend(ABC):
    name = "base"

    def __init__(self, timeout: Optional[int] = None) -> None:
        self.timeout = timeout or config.get_int("AI_TIMEOUT", 60)

    def _get_api_key(self, model: str) -> Optional[str]:
        if model.startswith("gemini/"):
            return config.get("GEMINI_API_KEY")
        if model.startswith("openai/"):
            return config.get("OPENAI_API_KEY")
        if model.startswith("claude/") or model.startswith("anthropic/"):
            return config.get("ANTHROPIC_API_KEY")
        if model.startswith("deepseek/"):
            return config.get("DEEPSEEK_API_KEY")
        if model.startswith("groq/"):
            return config.get("GROQ_API_KEY")
        return None

    def _handle_error(self, error: Exception, model: str) -> str:
        message = str(error)
        logger.error(f"AI Error ({model}): {message}")
        if "AuthenticationError" in type(error).__name__ or "401" in message:
            return f"🚫 Auth Error: Check your API Key for {model}."
        if "RateLimitError" in type(error).__name__ or "429" in message:
            return f"⏳ Rate Limit: You are sending requests too fast to {model}."
        if "NotFoundError" in type(error).__name__ or "404" in message:
            return f"❌ Model Not Found: {model} is not available."
        if "Timeout" in type(error).__name__ or "timed out" in message.lower():
            return f"⏱️ Timeout: The request to {model} took too long (> {self.timeout}s)."
        if "ServiceUnavailable" in type(error).__name__ or "503" in message:
            return f"🔌 Service Unavailable: {model} provider is down."
        return f"⚠️ Error: {message}"

    @abstractmethod
    def generate_content(self, prompt: str, model: str, tools: Optional[list] = None, callback=None) -> str:
        raise NotImplementedError

    @abstractmethod
    def chat_completion(self, messages: list, model: str, tools: Optional[list] = None, stream: bool = False):
        raise NotImplementedError

    @abstractmethod
    def stream_chat_completion(
        self,
        messages: list,
        model: str,
        tools: Optional[list] = None,
        on_delta: Optional[Callable[[str], None]] = None,
    ):
        raise NotImplementedError

    @abstractmethod
    def stream_content(self, prompt: str, model: str) -> Generator[str, None, None]:
        raise NotImplementedError


class LiteLLMBackend(Backend):
    name = "litellm"

    def __init__(self, timeout: Optional[int] = None) -> None:
        super().__init__(timeout)
        litellm.drop_params = True

    def _completion_kwargs(self, model: str, messages: list, tools: Optional[list], stream: bool) -> dict:
        kwargs = {
            "model": model,
            "messages": messages,
            "api_key": self._get_api_key(model),
            "timeout": self.timeout,
            "stream": stream,
        }
        if tools:
            kwargs["tools"] = tools
            kwargs["tool_choice"] = "auto"
        return kwargs

    def generate_content(
        self,
        prompt: str,
        model: str,
        tools: Optional[list] = None,
        callback: Optional[Callable] = None,
    ) -> str:
        try:
            response = litellm.completion(
                **self._completion_kwargs(model, [{"role": "user", "content": prompt}], tools, False)
            )
            message = response.choices[0].message
            content = message.content or ""
            tool_calls = getattr(message, "tool_calls", None)
            if callback:
                try:
                    callback(content, tool_calls)
                except TypeError:
                    callback(content)
            return content
        except Exception as error:
            message = self._handle_error(error, model)
            if callback:
                try:
                    callback(message, None)
                except TypeError:
                    callback(message)
            return message

    def chat_completion(
        self,
        messages: list,
        model: str,
        tools: Optional[list] = None,
        stream: bool = False,
    ):
        try:
            return litellm.completion(**self._completion_kwargs(model, messages, tools, stream))
        except Exception as error:
            logger.error(f"Chat Completion Error: {error}")
            raise error

    def stream_chat_completion(
        self,
        messages: list,
        model: str,
        tools: Optional[list] = None,
        on_delta: Optional[Callable[[str], None]] = None,
    ):
        try:
            content_parts: list[str] = []
            tool_calls: Dict[int, dict] = {}
            for chunk in litellm.completion(**self._completion_kwargs(model, messages, tools, True)):
                delta = chunk.choices[0].delta
                text = getattr(delta, "content", None)
                if text:
                    content_parts.append(text)
                    if on_delta:
                        on_delta(text)
                for item in getattr(delta, "tool_calls", None) or []:
                    index = getattr(item, "index", 0)
                    entry = tool_calls.setdefault(
                        index,
                        {"id": None, "type": "function", "function": {"name": "", "arguments": ""}},
                    )
                    if getattr(item, "id", None):
                        entry["id"] = item.id
                    function = entry["function"]
                    item_function = getattr(item, "function", None)
                    if item_function is not None:
                        if getattr(item_function, "name", None):
                            function["name"] += item_function.name
                        if getattr(item_function, "arguments", None):
                            function["arguments"] += item_function.arguments

            message = SimpleNamespace(
                content="".join(content_parts),
                tool_calls=[
                    SimpleNamespace(
                        id=entry["id"] or f"call_{index}",
                        type="function",
                        function=SimpleNamespace(**entry["function"]),
                    )
                    for index, entry in sorted(tool_calls.items())
                ] or None,
            )
            return SimpleNamespace(choices=[SimpleNamespace(message=message)])
        except Exception as error:
            logger.error(f"Stream Chat Completion Error: {error}")
            raise error

    def stream_content(self, prompt: str, model: str) -> Generator[str, None, None]:
        try:
            response = litellm.completion(
                **self._completion_kwargs(model, [{"role": "user", "content": prompt}], None, True)
            )
            for chunk in response:
                text = chunk.choices[0].delta.content
                if text:
                    yield text
        except Exception as error:
            yield f"\n\n[{self._handle_error(error, model)}]"


_BACKEND_FACTORIES: Dict[str, Callable[[], Backend]] = {"litellm": LiteLLMBackend}
_BACKEND_CACHE: Dict[str, Backend] = {}


def register_backend(name: str, factory: Callable[[], Backend], replace: bool = False) -> None:
    key = str(name or "").strip().lower()
    if not key:
        raise ValueError("el nombre del backend no puede estar vacío")
    if key in _BACKEND_FACTORIES and not replace:
        raise ValueError(f"backend ya registrado: {key}")
    _BACKEND_FACTORIES[key] = factory
    _BACKEND_CACHE.pop(key, None)


def unregister_backend(name: str) -> None:
    key = str(name or "").strip().lower()
    _BACKEND_FACTORIES.pop(key, None)
    _BACKEND_CACHE.pop(key, None)


def available_backends() -> list[str]:
    return sorted(_BACKEND_FACTORIES)


def is_opencode_backend(name: str | None) -> bool:
    """True para cualquier backend que use el catálogo de OpenCode."""
    return str(name or "").strip().lower() in {
        "opencode", "opencode-cli", "opencode-sdk"
    }


def get_backend(name: Optional[str] = None) -> Backend:
    key = str(name or config.get("AI_BACKEND", "litellm")).strip().lower()
    factory = _BACKEND_FACTORIES.get(key)
    if factory is None:
        raise ValueError(f"backend desconocido: {key}")
    if key not in _BACKEND_CACHE:
        _BACKEND_CACHE[key] = factory()
    return _BACKEND_CACHE[key]


def reset_backends() -> None:
    _BACKEND_CACHE.clear()


def _opencode_factory() -> Backend:
    from ai.opencode_backend import OpenCodeBackend

    return OpenCodeBackend()


register_backend("opencode", _opencode_factory)


def _opencode_cli_factory() -> Backend:
    from ai.nano_mcp_config import mcp_config_content
    from ai.opencode_cli_backend import OpenCodeCliBackend

    return OpenCodeCliBackend(
        model=config.get("OPENCODE_MODEL", "opencode/hy4-flash-free"),
        config_content=mcp_config_content(),
    )


register_backend("opencode-cli", _opencode_cli_factory)


def _opencode_sdk_factory() -> Backend:
    from ai.opencode_sdk_backend import OpenCodeSdkBackend

    return OpenCodeSdkBackend()


def _register_optional_sdk_backend() -> bool:
    """Registra ``opencode-sdk`` solo si ``opencode-python-sdk`` está instalado y usable."""
    try:
        sdk_module = importlib.import_module("opencode")
    except Exception as error:
        logger.warning("Backend opencode-sdk no disponible: %s", error)
        unregister_backend("opencode-sdk")
        return False
    if not hasattr(sdk_module, "OpencodeServer"):
        logger.warning("Backend opencode-sdk no disponible: el módulo opencode no expone OpencodeServer")
        unregister_backend("opencode-sdk")
        return False
    register_backend("opencode-sdk", _opencode_sdk_factory, replace=True)
    return True


_register_optional_sdk_backend()
