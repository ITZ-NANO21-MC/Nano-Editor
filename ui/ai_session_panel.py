"""Panel unificado «IA Chat»: LiteLLM / OpenCode ACP, CLI y SDK, con puente al Nano-Agent (T-104)."""
from __future__ import annotations

import os
import tkinter
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import customtkinter as ctk

from ai.backend import available_backends
from config import config
from core.command_registry import CommandRegistry
from event_bus import Events, event_bus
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


@dataclass
class EventCard:
    """Tarjeta plegable de un evento ACP (presentación, sin ejecución)."""

    frame: ctk.CTkFrame
    toggle_btn: ctk.CTkButton
    summary_label: ctk.CTkLabel
    body_label: ctk.CTkLabel
    kind: str
    summary_text: str = ""
    detail_text: str = ""
    expanded: bool = False
    tool_call_id: str = ""
    title: str = ""

    @property
    def summary(self) -> str:
        return self.summary_text

    def toggle(self) -> None:
        self.expanded = not self.expanded
        self.toggle_btn.configure(text="▾" if self.expanded else "▸")
        if self.expanded:
            self.body_label.pack(fill="x", padx=(26, 8), pady=(0, 6))
        else:
            self.body_label.pack_forget()

    def update_content(self, summary: str, detail: str = "", append: bool = True) -> None:
        self.summary_text = summary
        if detail:
            self.detail_text = (self.detail_text + "\n" + detail).strip() if append else detail
        self.summary_label.configure(text=self.summary_text)
        self.body_label.configure(text=self.detail_text or self.summary_text)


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

        # Visor estructurado de eventos ACP y slash commands (T-106).
        self.command_registry = CommandRegistry(self._workspace_root())
        self.event_cards: dict[str, EventCard] = {}
        self.pending_events: list[tuple[str, dict]] = []
        self._flush_scheduled = False
        self.slash_hint = ctk.CTkLabel(
            header, text="", font=("Segoe UI", 9), text_color="#888888", anchor="w"
        )
        self.slash_hint.grid(row=1, column=0, columnspan=8, sticky="w", padx=4, pady=(0, 2))
        self.gemini_panel.input_entry.bind("<KeyRelease>", self._on_input_changed)
        self.gemini_panel.input_entry.bind("<Return>", self._on_input_return)
        self._event_subscriptions = (
            (Events.OPENCODE_UPDATE, self._queue_event),
            (Events.OPENCODE_COMMANDS_UPDATED, self._on_acp_commands),
            (Events.OPENCODE_PERMISSION_RESOLVED, self._on_permission_resolved),
        )
        for event_name, callback in self._event_subscriptions:
            event_bus.subscribe(event_name, callback)

    def destroy(self) -> None:
        for event_name, callback in getattr(self, "_event_subscriptions", ()):
            event_bus.unsubscribe(event_name, callback)
        self._event_subscriptions = ()
        super().destroy()

    def _queue_event(self, payload, kind: str = "update") -> None:
        """Encola eventos del hilo ACP para renderizarlos en el hilo de Tk."""
        if not isinstance(payload, dict):
            return
        self.pending_events.append((kind, payload))
        if not self._flush_scheduled:
            self._flush_scheduled = True
            try:
                self.after(0, self._flush_events)
            except tkinter.TclError:
                self._flush_scheduled = False

    def _flush_events(self) -> None:
        self._flush_scheduled = False
        pending, self.pending_events = self.pending_events, []
        for kind, payload in pending:
            try:
                if kind == "resolved":
                    self._apply_permission_resolution(payload)
                else:
                    self.render_event(payload)
            except tkinter.TclError:
                return

    def render_event(self, payload: dict) -> EventCard | None:
        """Crea o actualiza una tarjeta de evento ACP; el visor no ejecuta nada."""
        kind = str(payload.get("sessionUpdate") or "")
        if kind == "agent_message_chunk":
            return None  # Ya se renderiza como respuesta en GeminiPanel.

        if kind == "agent_thought_chunk":
            thought = self.event_cards.get("thought")
            text = str(payload.get("text") or "")
            full_text = (thought.detail_text if thought is not None else "") + text
            preview = " ".join(full_text.split())[:80]
            summary = f"💭 Pensamiento · {preview}" if preview else "💭 Pensamiento"
            if thought is None:
                thought = self._create_event_card("thought", summary, full_text, expanded=False)
                self.event_cards["thought"] = thought
            else:
                thought.update_content(summary, full_text, append=False)
            return thought

        if kind == "available_commands_update":
            return None

        tool_id = str(payload.get("toolCallId") or "")
        if kind == "permission_request":
            key = f"perm:{tool_id}"
            message = str(payload.get("message") or payload.get("title") or "Permiso solicitado")
            detail = " · ".join(
                str(opt.get("name") or opt.get("kind")) for opt in payload.get("options") or []
                if isinstance(opt, dict)
            )
            card = self.event_cards.get(key)
            if card is None:
                card = self._create_event_card("permission", f"🔐 {message} (pendiente)", detail)
                card.tool_call_id = tool_id
                self.event_cards[key] = card
            return card

        if kind in ("tool_call", "tool_call_update"):
            key = f"tool:{tool_id or kind}"
            card = self.event_cards.get(key)
            title = str(payload.get("title") or (card.title if card else "") or payload.get("kind") or "Herramienta")
            status = str(payload.get("status") or "")
            summary = f"🔧 {title}" + (f" [{status}]" if status else "")
            detail_parts = []
            raw_input = payload.get("rawInput")
            if isinstance(raw_input, dict):
                for field in ("filePath", "path", "command", "title"):
                    if raw_input.get(field):
                        detail_parts.append(f"{field}: {raw_input[field]}")
            raw_output = payload.get("rawOutput")
            if isinstance(raw_output, dict) and raw_output.get("output"):
                detail_parts.append(f"resultado: {str(raw_output['output'])[:300]}")
            detail = "\n".join(detail_parts)
            if card is None:
                card = self._create_event_card("tool", summary, detail)
                card.tool_call_id = tool_id
                card.title = title
                self.event_cards[key] = card
            else:
                card.title = title
                card.update_content(summary, detail)
            return card

        summary = f"ℹ️ {kind}"
        card = self._create_event_card("event", summary, str(payload.get("text") or ""))
        self.event_cards[f"event:{len(self.event_cards)}"] = card
        return card

    def _create_event_card(self, kind: str, summary: str, detail: str, expanded: bool = False) -> EventCard:
        frame = ctk.CTkFrame(self.gemini_panel.content, fg_color=("#F4F4F6", "#262626"), corner_radius=6)
        frame.pack(fill="x", padx=10, pady=3)
        toggle_btn = ctk.CTkButton(
            frame, text="▾" if expanded else "▸", width=24, height=22,
            font=("Segoe UI", 10), fg_color="transparent", border_width=0,
        )
        toggle_btn.pack(side="left", padx=(4, 2), pady=4)
        summary_label = ctk.CTkLabel(
            frame, text=summary, font=("Segoe UI", 10, "bold"), anchor="w", justify="left",
            wraplength=560,
        )
        summary_label.pack(side="left", fill="x", expand=True, padx=(2, 6), pady=4)
        body_label = ctk.CTkLabel(
            frame, text=detail or summary, font=("Consolas", 10), anchor="w", justify="left",
            wraplength=560,
        )
        card = EventCard(
            frame=frame, toggle_btn=toggle_btn, summary_label=summary_label,
            body_label=body_label, kind=kind, summary_text=summary, detail_text=detail,
            expanded=expanded,
        )
        toggle_btn.configure(command=card.toggle)
        if expanded:
            body_label.pack(fill="x", padx=(26, 8), pady=(0, 6))
        self.gemini_panel._bind_mousewheel_to_widgets(frame)
        self.gemini_panel._scroll_to_bottom()
        return card

    def _on_acp_commands(self, payload) -> None:
        if not isinstance(payload, dict):
            return
        self.command_registry.register_acp_commands(
            payload.get("commands") or [], session_id=payload.get("sessionId")
        )

    def _on_permission_resolved(self, payload) -> None:
        self._queue_event(payload, kind="resolved")

    def _apply_permission_resolution(self, payload: dict) -> None:
        outcome = (payload.get("outcome") or {}).get("outcome", "")
        icon = "✅" if outcome == "selected" and "allow" in str((payload.get("outcome") or {}).get("optionId", "")) else "❌"
        tool_id = str(payload.get("toolCallId") or "")
        for key, card in self.event_cards.items():
            if card.kind == "permission" and tool_id and tool_id in key:
                try:
                    cleaned = card.summary_text.replace("(pendiente)", "").replace("✅", "").replace("❌", "").strip()
                    card.update_content(f"{cleaned} {icon}")
                except tkinter.TclError:
                    pass

    def slash_suggestions(self, prefix: str) -> list[tuple[str, str]]:
        """Devuelve `(comando, descripción)` para el prefijo escrito tras `/`."""
        text = str(prefix or "").strip()
        if not text.startswith("/"):
            return []
        needle, _, _ = text[1:].partition(" ")
        return [
            (f"/{name}", self.command_registry.get(name).description)
            for name in self.command_registry.complete(needle)
        ]

    def _on_input_changed(self, event=None) -> None:
        text = self.gemini_panel.input_entry.get()
        matches = self.slash_suggestions(text)
        self.slash_hint.configure(
            text="  ".join(f"{cmd} — {desc}" for cmd, desc in matches[:4]) if matches else ""
        )

    def _complete_slash(self) -> None:
        matches = self.slash_suggestions(self.gemini_panel.input_entry.get())
        if not matches:
            return
        self.gemini_panel.input_entry.delete(0, "end")
        self.gemini_panel.input_entry.insert(0, f"{matches[0][0]} ")
        self.slash_hint.configure(text=f"{matches[0][0]} — {matches[0][1]}")

    def expand_slash_input(self, raw_input: str) -> str:
        return self.command_registry.expand_input(raw_input)

    def _on_input_return(self, event=None):
        expanded = self.expand_slash_input(self.gemini_panel.input_entry.get())
        if expanded != self.gemini_panel.input_entry.get():
            self.gemini_panel.input_entry.delete(0, "end")
            self.gemini_panel.input_entry.insert(0, expanded)
        self.slash_hint.configure(text="")
        self.gemini_panel.send_query()
        return "break"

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
