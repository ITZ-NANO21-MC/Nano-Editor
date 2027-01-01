"""Panel de sesión IA: chat Gemini o sesión persistente de OpenCode por CLI."""
from __future__ import annotations

import threading
import tkinter as tk
from typing import Callable, Optional

import customtkinter as ctk

from config import config
from ui.gemini_panel import GeminiPanel


class AISessionPanel(ctk.CTkFrame):
    """Alterna entre el chat Gemini y una sesión de OpenCode (CLI)."""

    def __init__(self, master, gemini_client, context_provider: Callable[[], str], app=None, **kwargs):
        super().__init__(master, **kwargs)
        self.app = app
        self.tabs = ctk.CTkTabview(self)
        self.tabs.pack(fill="both", expand=True)
        self.tabs.add("Gemini chat")
        self.tabs.add("OpenCode")

        gemini_tab = self.tabs.tab("Gemini chat")
        self.gemini_panel = GeminiPanel(gemini_tab, gemini_client, context_provider, app)
        self.gemini_panel.pack(fill="both", expand=True)

        tab = self.tabs.tab("OpenCode")
        toolbar = ctk.CTkFrame(tab, fg_color="transparent")
        toolbar.pack(fill="x", padx=6, pady=4)
        ctk.CTkButton(toolbar, text="Reiniciar", width=90, command=self.restart).pack(side="left", padx=3)
        ctk.CTkButton(toolbar, text="Limpiar", width=80, command=self.clear).pack(side="left", padx=3)

        self.opencode_output = ctk.CTkTextbox(tab, wrap="word")
        self.opencode_output.pack(fill="both", expand=True, padx=6, pady=4)
        self.opencode_input = ctk.CTkEntry(tab, placeholder_text="Prompt para OpenCode…")
        self.opencode_input.pack(fill="x", padx=6, pady=(0, 6))
        self.opencode_input.bind("<Return>", lambda _event: self._send_prompt())

        self._backend = None
        self._pending_chunks: list[str] = []
        self._worker_done = True
        self._command: Optional[list[str]] = None
        self._model = str(config.get("OPENCODE_MODEL", "opencode/hy4-flash-free"))
        self._config_content: Optional[dict] = None

    def configure_opencode(
        self,
        command: Optional[list[str]] = None,
        model: Optional[str] = None,
        config_content: Optional[dict] = None,
    ) -> None:
        """Configura el backend CLI usado por la pestaña OpenCode."""
        from ai.nano_mcp_config import mcp_config_content
        from ai.opencode_cli_backend import OpenCodeCliBackend

        self._command = list(command or ["opencode", "run"])
        self._model = model or self._model
        self._config_content = mcp_config_content(config_content)
        self._backend = OpenCodeCliBackend(
            command=self._command,
            model=self._model,
            config_content=self._config_content,
        )

    def set_mode(self, mode: str) -> None:
        self.tabs.set(mode)

    def _append(self, text: str) -> None:
        self.opencode_output.insert("end", text)
        self.opencode_output.see("end")

    def _send_prompt(self) -> None:
        prompt = self.opencode_input.get().strip()
        if not prompt:
            return
        self.opencode_input.delete(0, "end")
        self._append(f"\n› {prompt}\n")
        backend = self._backend
        if backend is None:
            if self._command is None:
                self.configure_opencode()
                backend = self._backend
        if backend is None:
            self._append("OpenCode no disponible\n")
            return

        self._pending_chunks = []
        self._worker_done = False

        def worker() -> None:
            try:
                backend.generate_content(
                    prompt,
                    self._model,
                    callback=self._pending_chunks.append,
                )
            except Exception as error:
                self._pending_chunks.append(f"❌ {error}\n")
            finally:
                self._worker_done = True

        threading.Thread(target=worker, daemon=True).start()
        self._poll_chunks()

    def _poll_chunks(self) -> None:
        """Traslada los chunks al hilo UI sin llamar a Tk desde el worker."""
        if self._pending_chunks:
            chunk = "".join(self._pending_chunks)
            self._pending_chunks = []
            self._append(chunk)
        if not self._worker_done:
            self.after(50, self._poll_chunks)

    def restart(self) -> None:
        self._backend = None
        if self._command is not None:
            self.configure_opencode(self._command, self._model, self._config_content)
        self._append("\n— sesión reiniciada —\n")

    def clear(self) -> None:
        self.opencode_output.delete("1.0", "end")

    def focus(self) -> None:
        """Mantiene la API usada por editor_view."""
        if self.tabs.get() == "OpenCode":
            self.opencode_input.focus_set()
        else:
            self.gemini_panel.focus()
