"""Backend de OpenCode basado en subproceso CLI (JSONL por stdout)."""
from __future__ import annotations

import json
import os
import subprocess
from types import SimpleNamespace
from typing import Callable, Generator, Optional

from ai.backend import Backend
from ai.cli_contract import CliSpec


class OpenCodeCliBackend(Backend):
    name = "opencode-cli"

    def __init__(
        self,
        timeout: Optional[int] = None,
        command: Optional[list[str]] = None,
        workspace_root: Optional[str] = None,
        spec: Optional[CliSpec] = None,
        config_content: Optional[dict] = None,
        model: Optional[str] = None,
    ) -> None:
        super().__init__(timeout)
        self.spec = spec or CliSpec(
            name="opencode",
            command=list(command or ["opencode", "run"]),
            timeout=self.timeout,
        )
        self.command = list(command or self.spec.command)
        self.workspace_root = str(workspace_root or os.getcwd())
        self.config_content = config_content
        self.default_model = model
        self._session_id: Optional[str] = None

    def _args(self, prompt: str, model: str) -> list[str]:
        args = list(self.command) + ["--format", self.spec.output_format]
        selected = model or self.default_model
        if selected:
            args += [self.spec.model_flag, selected]
        if self._session_id:
            args += ["--session", self._session_id]
        if self.spec.prompt_mode == "stdin":
            return args
        return args + [prompt]

    def _run(self, prompt: str, model: str, on_delta=None) -> str:
        env = os.environ.copy()
        env.update(self.spec.env)
        if self.config_content:
            env["OPENCODE_CONFIG_CONTENT"] = json.dumps(self.config_content)
        process = subprocess.Popen(
            self._args(prompt, model),
            cwd=self.workspace_root,
            stdin=subprocess.PIPE if self.spec.prompt_mode == "stdin" else None,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
            env=env,
        )
        if self.spec.prompt_mode == "stdin" and process.stdin is not None:
            process.stdin.write(prompt)
            process.stdin.close()
        chunks: list[str] = []
        errors: list[str] = []
        assert process.stdout is not None
        for line in process.stdout:
            line = line.strip()
            if not line:
                continue
            try:
                message = json.loads(line)
            except json.JSONDecodeError:
                errors.append(line[:200])
                continue
            session_id = message.get("sessionID")
            if session_id:
                self._session_id = session_id
            part = message.get("part") or {}
            if message.get("type") == "text" and part.get("type") == "text":
                text = str(part.get("text") or "")
                chunks.append(text)
                if on_delta:
                    on_delta(text)
            if message.get("type") == "error" or message.get("error"):
                errors.append(
                    str(message.get("message") or message.get("error") or "error ACP")[:300]
                )
        try:
            process.wait(timeout=self.timeout)
        except subprocess.TimeoutExpired:
            process.kill()
            self._session_id = None
            raise RuntimeError(f"OpenCode CLI superó el timeout de {self.timeout}s")
        if process.returncode or errors:
            self._session_id = None
            stderr = process.stderr.read()[:400] if process.stderr else ""
            detail = "; ".join(item for item in errors + [stderr] if item)
            raise RuntimeError(
                f"OpenCode CLI terminó con código {process.returncode}: {detail}"
            )
        return "".join(chunks)

    def generate_content(self, prompt, model, tools=None, callback=None) -> str:
        return self._run(prompt, model, callback)

    def chat_completion(self, messages, model, tools=None, stream=False):
        prompt = "\n\n".join(
            str(item.get("content", "")) for item in messages if isinstance(item, dict)
        )
        text = self._run(prompt, model)
        message = SimpleNamespace(content=text, tool_calls=None)
        return SimpleNamespace(choices=[SimpleNamespace(message=message)])

    def stream_chat_completion(self, messages, model, tools=None, on_delta=None):
        prompt = "\n\n".join(
            str(item.get("content", "")) for item in messages if isinstance(item, dict)
        )
        text = self._run(prompt, model, on_delta)
        message = SimpleNamespace(content=text, tool_calls=None)
        return SimpleNamespace(choices=[SimpleNamespace(message=message)])

    def stream_content(self, prompt: str, model: str) -> Generator[str, None, None]:
        chunks: list[str] = []
        self._run(prompt, model, chunks.append)
        yield from chunks

    def new_session(self) -> None:
        """Descartar el ID de sesión para la siguiente llamada."""
        self._session_id = None
