"""Backend opcional basado en ``opencode-python-sdk``."""
from __future__ import annotations

import os
from types import SimpleNamespace
from typing import Generator, Optional

from ai.backend import Backend
from config import config


def _load_sdk():
    try:
        import opencode
    except ImportError as error:
        raise RuntimeError(
            "opencode-python-sdk no está instalado (pip install opencode-python-sdk)"
        ) from error
    return opencode


class OpenCodeSdkBackend(Backend):
    name = "opencode-sdk"

    def __init__(
        self,
        timeout: Optional[int] = None,
        workspace_root: Optional[str] = None,
        model: Optional[str] = None,
        sdk_module=None,
    ) -> None:
        super().__init__(timeout)
        self.workspace_root = str(workspace_root or os.getcwd())
        self.model = model or config.get("OPENCODE_MODEL", "opencode/hy4-flash-free")
        self._module = sdk_module if sdk_module is not None else _load_sdk()
        self._server = None
        self._client = None

    def _ensure(self):
        if self._client is not None:
            return self._client
        self._server = self._module.OpencodeServer(
            cwd=self.workspace_root,
            config={"model": self.model},
        )
        self._server.__enter__()
        self._client = self._server.client()
        return self._client

    def _ask(self, prompt: str) -> str:
        result = self._ensure().session.run(prompt, timeout=self.timeout)
        return str(getattr(result, "text", result) or "")

    def generate_content(self, prompt, model, tools=None, callback=None) -> str:
        return self._ask(prompt)

    def chat_completion(self, messages, model, tools=None, stream=False):
        prompt = "\n\n".join(
            str(item.get("content", "")) for item in messages if isinstance(item, dict)
        )
        message = SimpleNamespace(content=self._ask(prompt), tool_calls=None)
        return SimpleNamespace(choices=[SimpleNamespace(message=message)])

    def stream_chat_completion(self, messages, model, tools=None, on_delta=None):
        prompt = "\n\n".join(
            str(item.get("content", "")) for item in messages if isinstance(item, dict)
        )
        text = self._ask(prompt)
        if on_delta:
            on_delta(text)
        message = SimpleNamespace(content=text, tool_calls=None)
        return SimpleNamespace(choices=[SimpleNamespace(message=message)])

    def stream_content(self, prompt: str, model: str) -> Generator[str, None, None]:
        yield self._ask(prompt)

    def close(self) -> None:
        if self._server is not None:
            self._server.__exit__(None, None, None)
            self._server = None
            self._client = None
