"""Panel unificado «IA Chat»: LiteLLM / OpenCode ACP, CLI y SDK, con puente al Nano-Agent (T-104)."""
from __future__ import annotations

import os
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

import customtkinter as ctk

from ai.backend import available_backends
from config import config
from ui.gemini_client import GeminiClient
from ui.gemini_panel import GeminiPanel

_BACKEND_ORDER = ("litellm", "opencode", "opencode-cli", "opencode-sdk")
_BACKEND_LABELS = {
    "litellm": "LiteLLM",
    "opencode": "OpenCode ACP",
    "opencode-cli": "OpenCode CLI",
    "opencode-sdk": "OpenCode SDK",
}
_MODE_ALIASES = {
    "gemini": "litellm",
    "litellm": "litellm",
    _BACKEND_LABELS["litellm"].lower(): "litellm",
    "opencode": "opencode",
    "opencode-acp": "opencode",
    _BACKEND_LABELS["opencode"].lower(): "opencode",
    "opencode-cli": "opencode-cli",
    _BACKEND_LABELS["opencode-cli"].lower(): "opencode-cli",
    "opencode-sdk": "opencode-sdk",
    _BACKEND_LABELS["opencode-sdk"].lower(): "opencode-sdk",
}


class AISessionPanel(ctk.CTkFrame):
    """Vista única de chat IA con selector de backend y puente con el Nano-Agent."""

    def __init__(self, master, gemini_client, context_provider: Callable[[], str], app=None, **kwargs):
        super().__init__(master, **kwargs)
        self.app = app
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self.available_backend_names = [name for name in _BACKEND_ORDER if name in available_backends()]
        if not self.available_backend_names:
            self.available_backend_names = ["litellm"]

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=6, pady=(4, 2))
        header.grid_columnconfigure(1, weight=1)

        self.title_label = ctk.CTkLabel(header, text="IA Chat", font=("Segoe UI", 12, "bold"))
        self.title_label.grid(row=0, column=0, sticky="w", padx=(2, 8))

        self.backend_selector = ctk.CTkOptionMenu(
            header,
            values=[_BACKEND_LABELS[name] for name in self.available_backend_names],
            command=self.set_mode,
            width=150,
        )
        self.backend_selector.grid(row=0, column=1, sticky="w")

        self.agent_label = ctk.CTkLabel(header, text="Nano-Agent", font=("Segoe UI", 10))
        self.agent_label.grid(row=0, column=2, sticky="e", padx=(8, 2))

        self.delegate_btn = ctk.CTkButton(
            header, text="Delegar al agente", width=130, command=self.delegate_to_agent
        )
        self.delegate_btn.grid(row=0, column=3, padx=2)

        self.view_chat_btn = ctk.CTkButton(
            header, text="Ver en chat", width=100, command=self.show_chat
        )
        self.view_chat_btn.grid(row=0, column=4, padx=2)

        self.context_indicator = ctk.CTkLabel(
            header, text="📁 contexto", font=("Segoe UI", 9), text_color="#888888"
        )
        self.context_indicator.grid(row=0, column=5, padx=(8, 2))

        self.project_mode_btn = ctk.CTkButton(
            header, text="🏗️ Modo proyecto", width=125, command=self.toggle_project_mode,
            fg_color="transparent", border_width=1,
        )
        self.project_mode_btn.grid(row=0, column=6, padx=2)
        if getattr(self.app, "ai_file_ops", None) is None:
            self.project_mode_btn.configure(state="disabled")

        self.include_context_var = ctk.BooleanVar(value=True)
        self.context_check = ctk.CTkCheckBox(
            header, text="Contexto del chat", variable=self.include_context_var,
            font=("Segoe UI", 10), checkbox_width=14, checkbox_height=14,
        )
        self.context_check.grid(row=0, column=7, padx=(8, 2))

        self._custom_backends: dict[str, object] = {}
        self.chat_client = gemini_client or GeminiClient("litellm")
        self.gemini_panel = GeminiPanel(self, self.chat_client, context_provider, app)
        self.gemini_panel.grid(row=1, column=0, sticky="nsew")

        initial = str(config.get("AI_BACKEND", "litellm")).strip().lower()
        self.mode = initial if initial in self.available_backend_names else "litellm"
        self.set_mode(self.mode)

    def configure_opencode(
        self,
        command: list[str] | None = None,
        model: str | None = None,
        config_content: dict | None = None,
    ) -> None:
        """Configura un backend CLI concreto (compatible con pruebas y arranque)."""
        from ai.nano_mcp_config import mcp_config_content
        from ai.opencode_cli_backend import OpenCodeCliBackend

        backend = OpenCodeCliBackend(
            command=list(command or ["opencode", "run"]),
            model=model,
            config_content=mcp_config_content(config_content),
        )
        self._custom_backends["opencode-cli"] = backend
        self.set_mode("opencode-cli")

    def set_mode(self, mode: str) -> None:
        """Selecciona el backend activo de la vista única."""
        key = _MODE_ALIASES.get(str(mode or "").strip().lower())
        if key is None or key not in self.available_backend_names:
            return
        self.mode = key
        self.backend_selector.set(_BACKEND_LABELS[key])
        custom = self._custom_backends.get(key)
        self.chat_client = GeminiClient(backend=custom) if custom is not None else GeminiClient(key)
        self.gemini_panel.set_client(self.chat_client)

    def _active_prompt(self) -> str:
        return str(self.gemini_panel.input_entry.get()).strip()

    def _clear_active_prompt(self) -> None:
        self.gemini_panel.input_entry.delete(0, "end")

    def _workspace_root(self) -> Path:
        app = getattr(self, "app", None)
        manager = getattr(app, "workspace_manager", None)
        folders = getattr(manager, "folders", None) if manager is not None else None
        if folders:
            return Path(str(folders[0]))
        file_tree = getattr(app, "file_tree", None)
        current = getattr(file_tree, "current_path", "") if file_tree is not None else ""
        return Path(str(current or os.getcwd()))

    def build_delegation_context(self, max_messages: int = 6, max_chars: int = 2400) -> str:
        """Resume el chat para el Nano-Agent y guarda la transcripción completa."""
        history = list(self.gemini_panel.get_chat_history())
        if not history:
            return ""
        backend = _BACKEND_LABELS.get(self.mode, self.mode)
        model = str(getattr(self.chat_client, "resolve_model", lambda: "")() or "")
        transcript_path = ""
        try:
            folder = self._workspace_root() / ".nano" / "chat"
            folder.mkdir(parents=True, exist_ok=True)
            path = folder / "last_chat_context.md"
            lines = [
                f"# Contexto del panel IA Chat ({datetime.now().isoformat(timespec='seconds')})",
                f"- Backend: {backend}",
                f"- Modelo: {model}",
                "",
            ]
            for item in history:
                lines.append(f"## {str(item.get('role', 'unknown')).title()}\n{item.get('content', '')}\n")
            path.write_text("\n".join(lines), encoding="utf-8")
            transcript_path = str(path)
        except OSError:
            pass

        parts = [f"[Contexto del panel IA Chat · backend={backend}" + (f" · modelo={model}" if model else "") + "]"]
        for item in history[-max_messages:]:
            role = "Usuario" if item.get("role") == "user" else "IA"
            text = " ".join(str(item.get("content", "")).split())[:600]
            parts.append(f"- {role}: {text}")
        summary = "\n".join(parts)
        if len(summary) > max_chars:
            summary = summary[:max_chars] + "…"
        if transcript_path:
            summary += f"\nTranscripción completa: {transcript_path}"
        return summary

    def delegate_to_agent(self) -> bool:
        """Pasa el prompt y (opcionalmente) el contexto del chat al Nano-Agent."""
        agent_panel = getattr(self.app, "agent_panel", None)
        goal_entry = getattr(agent_panel, "goal_entry", None)
        prompt = self._active_prompt()
        if goal_entry is None or not prompt:
            return False
        goal = prompt
        include_context = getattr(self, "include_context_var", None)
        if include_context is None or include_context.get():
            context = self.build_delegation_context()
            if context:
                goal = f"{prompt}\n\n{context}"
        goal_entry.delete(0, "end")
        goal_entry.insert(0, goal)
        self._clear_active_prompt()
        start = getattr(agent_panel, "start_agent", None)
        if callable(start):
            start()
        return True

    def show_chat(self) -> bool:
        """Muestra la vista «IA Chat» (puente desde el Nano-Agent)."""
        app = getattr(self, "app", None)
        sidebar = getattr(app, "sidebar", None)
        if sidebar is not None and hasattr(sidebar, "show_ai_var"):
            sidebar.show_ai_var.set(True)
            update = getattr(sidebar, "update_panels", None)
            if callable(update):
                update()
        elif app is not None and getattr(app, "gemini_panel", None) is self and not self.grid_info():
            self.grid()
        if self.grid_info():
            self.focus()
        return bool(self.grid_info())

    def toggle_project_mode(self) -> None:
        """Activa/desactiva la generación explícita de estructura de proyecto."""
        enabled = not self.gemini_panel.project_mode
        self.gemini_panel.set_project_mode(enabled)
        self.project_mode_btn.configure(
            text="🏗️ Proyecto: ON" if enabled else "🏗️ Modo proyecto",
            fg_color="#FF9800" if enabled else "transparent",
        )

    def focus(self) -> None:
        """Mantiene la API usada por editor_view."""
        self.gemini_panel.focus()
