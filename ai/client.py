"""Cliente de IA delgado que delega en un backend lazy."""
from __future__ import annotations

from typing import Callable, Generator, Optional

import litellm

from ai.backend import Backend, get_backend
from config import config
from logger import logger


class AIClient:
    """API estable de NanoEditor sobre el backend configurado."""

    def __init__(self) -> None:
        self.timeout: int = config.get_int("AI_TIMEOUT", 60)
        self._backend: Optional[Backend] = None

    @property
    def backend(self) -> Backend:
        if self._backend is None:
            try:
                self._backend = get_backend()
            except ValueError as error:
                logger.warning(f"{error}; usando backend litellm")
                self._backend = get_backend("litellm")
        return self._backend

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
        return self.backend.generate_content(prompt, model, tools, callback)

    def chat_completion(
        self,
        messages: list,
        model: str,
        tools: Optional[list] = None,
        stream: bool = False,
    ):
        return self.backend.chat_completion(messages, model, tools, stream)

    def stream_chat_completion(
        self,
        messages: list,
        model: str,
        tools: Optional[list] = None,
        on_delta: Optional[Callable[[str], None]] = None,
    ):
        return self.backend.stream_chat_completion(messages, model, tools, on_delta)

    def stream_content(self, prompt: str, model: str) -> Generator[str, None, None]:
        yield from self.backend.stream_content(prompt, model)
