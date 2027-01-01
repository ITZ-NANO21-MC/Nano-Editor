"""Backend opcional de OpenCode sobre Agent Client Protocol (ACP)."""
from __future__ import annotations

import json
import os
import subprocess
import threading
from pathlib import Path
from typing import Callable, Generator, Optional

from ai.acp_session import SessionQueueRegistry, session_queues
from ai.backend import Backend
from ai.nano_mcp_config import acp_mcp_servers
from ai.opencode_catalog import OpenCodeCatalog
from config import config
from event_bus import Events, event_bus
from logger import logger

_PROTOCOL_VERSION = 1
_PERMISSION_OPTIONS = (
    {"optionId": "allow-once", "name": "Allow once", "kind": "allow_once"},
    {"optionId": "reject-once", "name": "Reject", "kind": "reject_once"},
)


class OpenCodeBackend(Backend):
    name = "opencode"

    def __init__(
        self,
        timeout: Optional[int] = None,
        command: Optional[str] = None,
        workspace_root: Optional[str] = None,
        permission_callback: Optional[Callable[[dict], bool]] = None,
        popen_factory: Optional[Callable] = None,
        catalog: Optional[OpenCodeCatalog] = None,
        queue_registry: Optional[SessionQueueRegistry] = None,
    ) -> None:
        super().__init__(timeout)
        root = Path(workspace_root or os.getcwd()).expanduser().resolve()
        if not root.is_dir():
            raise ValueError(f"workspace no válido: {root}")
        self.workspace_root = root
        self.catalog = catalog or OpenCodeCatalog(root)
        self.command = str(command or config.get("OPENCODE_COMMAND", "opencode"))
        self.permission_callback = permission_callback
        self.popen_factory = popen_factory or subprocess.Popen
        self._process = None
        self._stderr_thread = None
        self._next_id = 0
        self._session_id = None
        self._capabilities = {}
        self._init_lock = threading.Lock()
        self.queue_registry = queue_registry or session_queues
        self._on_delta: Optional[Callable[[str], None]] = None
        self._assembled: list[str] = []
        self.available_commands: list[str] = []
        self._last_auto_skills: list[str] = []

    def _start_process(self) -> None:
        if self._process is not None and self._process.poll() is None:
            return
        self._process = self.popen_factory(
            [self.command, "acp"],
            cwd=str(self.workspace_root),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
        )
        self._stderr_thread = threading.Thread(target=self._drain_stderr, daemon=True)
        self._stderr_thread.start()

    def _drain_stderr(self) -> None:
        stream = getattr(self._process, "stderr", None)
        if stream is None:
            return
        try:
            for line in stream:
                if line.strip():
                    logger.debug(f"OpenCode ACP: {line.strip()[:300]}")
        except Exception:
            pass

    def _write(self, message: dict) -> None:
        stdin = self._process.stdin
        stdin.write(json.dumps(message, ensure_ascii=False) + "\n")
        stdin.flush()

    def _send_notification(self, method: str, params: dict) -> None:
        self._write({"jsonrpc": "2.0", "method": method, "params": params})

    def _send_request(self, method: str, params: dict) -> dict:
        request_id = self._next_id
        self._next_id += 1
        self._write({"jsonrpc": "2.0", "id": request_id, "method": method, "params": params})

        while True:
            line = self._process.stdout.readline()
            if line == "":
                raise RuntimeError("OpenCode ACP cerró la salida antes de responder")
            try:
                message = json.loads(line)
            except json.JSONDecodeError:
                logger.warning("Mensaje ACP inválido descartado")
                continue

            is_response = (
                message.get("id") == request_id
                and ("result" in message or "error" in message)
            )
            if is_response:
                if "error" in message:
                    raise self._protocol_error(message["error"])
                return message.get("result") or {}
            if "method" in message and "id" in message:
                self._handle_incoming_request(message)
                continue
            self._handle_notification(message)

    @staticmethod
    def _protocol_error(error: dict) -> RuntimeError:
        code = error.get("code", -1)
        message = str(error.get("message", "error ACP"))
        detail = json.dumps(error.get("data"), ensure_ascii=False) if error.get("data") else ""
        if "auth_required" in message or "auth_required" in detail:
            return RuntimeError("🚫 OpenCode requiere autenticación: ejecuta `opencode auth login`")
        if "429" in message or "rate" in message.lower():
            return RuntimeError("⏳ OpenCode: proveedor con rate limit; espera antes de reintentar")
        return RuntimeError(f"⚠️ OpenCode ACP {code}: {message}")

    def _handle_notification(self, message: dict) -> None:
        if message.get("method") != "session/update":
            return
        params = message.get("params") or {}
        update = params.get("update") or {}
        kind = update.get("sessionUpdate")
        if kind == "available_commands_update":
            commands = [
                str(item.get("name", ""))
                for item in update.get("availableCommands", []) or []
                if isinstance(item, dict) and item.get("name")
            ]
            self.available_commands = commands
            event_bus.emit(
                Events.OPENCODE_COMMANDS_UPDATED,
                {"sessionId": params.get("sessionId"), "commands": commands},
            )
            return
        content = update.get("content") or {}
        text = str(content.get("text", "")) if isinstance(content, dict) else ""
        if kind == "agent_message_chunk":
            if text:
                self._assembled.append(text)
                if self._on_delta:
                    self._on_delta(text)
        elif kind == "agent_thought_chunk":
            if text and self._on_delta:
                self._on_delta(f"<thinking>{text}</thinking>")
        payload = dict(update)
        payload.update(
            {
                "sessionId": params.get("sessionId"),
                "sessionUpdate": kind,
                "text": text[:200],
                "toolCallId": update.get("toolCallId") or (update.get("toolCall") or {}).get("toolCallId"),
            }
        )
        event_bus.emit(Events.OPENCODE_UPDATE, payload)

    def _resolve_permission(self, params: dict) -> dict:
        options = params.get("options") or list(_PERMISSION_OPTIONS)
        if self.permission_callback is not None:
            allowed = bool(self.permission_callback(params))
        else:
            allowed = config.get_bool("OPENCODE_AUTO_APPROVE", False)
        wanted = "allow_once" if allowed else "reject_once"
        option = next((item for item in options if item.get("kind") == wanted), None)
        if option is None:
            option = next((item for item in options if str(item.get("kind", "")).startswith("reject")), None)
        if option is None:
            return {"outcome": "cancelled"}
        return {"outcome": "selected", "optionId": option.get("optionId")}

    def _handle_incoming_request(self, message: dict) -> None:
        if message.get("method") != "session/request_permission":
            return
        params = message.get("params") or {}
        tool_call = params.get("toolCall") or {}
        event_bus.emit(
            Events.OPENCODE_UPDATE,
            {
                "sessionId": params.get("sessionId"),
                "sessionUpdate": "permission_request",
                "toolCallId": tool_call.get("toolCallId"),
                "title": tool_call.get("title", ""),
                "message": str(params.get("message", "")),
                "options": list(params.get("options") or _PERMISSION_OPTIONS),
                "text": str(params.get("message", ""))[:200],
            },
        )
        outcome = self._resolve_permission(params)
        self._write({"jsonrpc": "2.0", "id": message.get("id"), "result": {"outcome": outcome}})
        event_bus.emit(
            Events.OPENCODE_PERMISSION_RESOLVED,
            {
                "sessionId": params.get("sessionId"),
                "toolCallId": tool_call.get("toolCallId"),
                "outcome": outcome,
            },
        )

    def _ensure_session(self) -> None:
        if self._session_id:
            return
        with self._init_lock:
            if self._session_id:
                return
            self._start_process()
            result = self._send_request(
                "initialize",
                {
                    "protocolVersion": _PROTOCOL_VERSION,
                    "clientCapabilities": {
                        "auth": {"terminal": False},
                        "fs": {"readTextFile": False, "writeTextFile": False},
                        "terminal": False,
                        "session": {"notices": {}},
                    },
                    "clientInfo": {
                        "name": "nanoeditor",
                        "title": "NanoEditor",
                        "version": "1.0.0",
                    },
                },
            )
            version = int(result.get("protocolVersion", _PROTOCOL_VERSION))
            if version != _PROTOCOL_VERSION:
                raise RuntimeError(f"ACP {version} no soportado por NanoEditor")
            self._capabilities = result.get("agentCapabilities") or {}
            session = self._send_request(
                "session/new",
                {"cwd": str(self.workspace_root), "mcpServers": acp_mcp_servers()},
            )
            self._session_id = session.get("sessionId")
            if not self._session_id:
                raise RuntimeError("OpenCode ACP no devolvió sessionId")

    def _prompt(self, text: str, on_delta: Optional[Callable[[str], None]] = None) -> str:
        self._ensure_session()
        if self.catalog.has_changed():
            self.catalog.refresh()
        prefix = self.catalog.prompt_prefix()
        if config.get_bool("AI_SKILLS_AUTO", True):
            limit = config.get_int("AI_SKILLS_AUTO_LIMIT", 2)
            auto_prefix, auto_items = self.catalog.auto_prefix(str(text or ""), limit)
            prefix += auto_prefix
            names = [item.name for item in auto_items]
            if names and names != self._last_auto_skills:
                event_bus.emit(Events.OPENCODE_SKILLS_AUTO, {"skills": names})
            self._last_auto_skills = names
        else:
            self._last_auto_skills = []
        prompt_text = prefix + str(text or "")
        session_id = self._session_id

        def send_prompt():
            self._on_delta = on_delta
            self._assembled = []
            try:
                return self._send_request(
                    "session/prompt",
                    {
                        "sessionId": session_id,
                        "prompt": [{"type": "text", "text": prompt_text}],
                    },
                )
            finally:
                self._on_delta = None

        future = self.queue_registry.get(session_id).submit(send_prompt)
        result = future.result(timeout=self.timeout)
        stop_reason = result.get("stopReason", "end_turn")
        if stop_reason not in ("end_turn", "max_tokens", "max_turn_requests"):
            return f"⚠️ OpenCode detuvo la sesión: {stop_reason}"
        return "".join(self._assembled)

    def cancel(self) -> None:
        if self._session_id and self._process is not None:
            self._send_notification("session/cancel", {"sessionId": self._session_id})

    def close(self) -> None:
        process = self._process
        if process is None:
            return
        try:
            if process.poll() is None:
                process.terminate()
                process.wait(timeout=5)
        except Exception:
            try:
                process.kill()
            except Exception:
                pass
        self._process = None
        if self._session_id:
            self.queue_registry.remove(self._session_id)
        self._session_id = None

    def generate_content(self, prompt, model, tools=None, callback=None) -> str:
        try:
            chunks = []
            content = self._prompt(prompt, chunks.append)
            if callback:
                callback(content, None)
            return content
        except RuntimeError as error:
            message = str(error)
            if callback:
                callback(message, None)
            return message

    def chat_completion(self, messages, model, tools=None, stream=False):
        from types import SimpleNamespace

        prompt = "\n\n".join(
            str(item.get("content", "")) for item in messages if isinstance(item, dict)
        )
        content = self._prompt(prompt)
        message = SimpleNamespace(content=content, tool_calls=None)
        return SimpleNamespace(choices=[SimpleNamespace(message=message)])

    def stream_chat_completion(self, messages, model, tools=None, on_delta=None):
        from types import SimpleNamespace

        prompt = "\n\n".join(
            str(item.get("content", "")) for item in messages if isinstance(item, dict)
        )
        chunks: list[str] = []

        def capture(delta: str) -> None:
            chunks.append(delta)
            if on_delta:
                on_delta(delta)

        result = self._prompt(prompt, capture)
        message = SimpleNamespace(content=result, tool_calls=None)
        return SimpleNamespace(choices=[SimpleNamespace(message=message)])

    def stream_content(self, prompt: str, model: str) -> Generator[str, None, None]:
        chunks: list[str] = []
        self._prompt(prompt, chunks.append)
        yield from chunks
