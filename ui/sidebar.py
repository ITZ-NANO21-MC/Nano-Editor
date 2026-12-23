"""VS Code style sidebar with activity bar."""
import os
import threading
import tkinter as tk

import customtkinter as ctk
from pygments.styles import get_all_styles

from ai.backend import available_backends, is_opencode_backend
from ai.model_catalog import catalog_for, load_cached_models, save_cached_models
from ai.opencode_models import list_models
from core.icon_utils import render_ctk_icon, render_icon
from event_bus import Events, event_bus
from ui.methodology_window import MethodologyWindow


class VSCodeSidebar(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, width=48, fg_color=("#E5E5E5", "#333333"), corner_radius=0)
        self.pack_propagate(False)
        self.app = app
        self.current_view = "explorer"
        
        # Icon cache to prevent garbage collection
        self.icons = {}
        self._create_icons()
        
        # Activity buttons
        self.buttons = {}
        
        activities = [
            ("copy", "explorer", "Explorer (Ctrl+Shift+E)"),
            ("search", "search", "Search (Ctrl+Shift+F)"),
            ("code-branch", "source", "Source Control (Ctrl+Shift+G)"),
            ("play", "run", "Run and Debug (Ctrl+Shift+D)"),
            ("flask", "tests", "Test Explorer"),
            ("robot", "ai", "AI Assistant (Ctrl+Shift+A)"),
            ("brain", "agent", "Nano-Agent (Ctrl+Shift+Z)"),
            ("boxes", "extensions", "Extensions (Ctrl+Shift+X)"),
        ]
        
        # Top buttons
        for icon_name, view, tooltip in activities:
            btn = ctk.CTkButton(
                self, image=self.icons.get(icon_name), text="", 
                width=48, height=48,
                fg_color="transparent",
                hover_color=("#D0D0D0", "#2A2D2E"),
                corner_radius=0,
                command=lambda v=view: self.switch_view(v)
            )
            btn.pack(side="top")
            self.buttons[view] = btn
            self._create_tooltip(btn, tooltip)
        
        # Spacer
        # Sin altura propia: un spacer de 200 px empuja los botones inferior-
        # es fuera de la barra cuando la ventana es baja (bug reportado).
        spacer = ctk.CTkFrame(self, fg_color="transparent", height=0)
        spacer.pack(side="top", expand=True, fill="both")
        
        # Bottom buttons
        bottom_activities = [
            ("user-circle", "account", "Account"),
            ("cog", "settings", "Settings (Ctrl+,)"),
        ]
        
        for icon_name, view, tooltip in bottom_activities:
            btn = ctk.CTkButton(
                self, image=self.icons.get(icon_name), text="",
                width=48, height=48,
                fg_color="transparent",
                hover_color=("#D0D0D0", "#2A2D2E"),
                corner_radius=0,
                command=lambda v=view: self.switch_view(v)
            )
            btn.pack(side="bottom")
            self.buttons[view] = btn
            self._create_tooltip(btn, tooltip)
        
        self.set_active("explorer")

    def _create_icons(self):
        """Creates FontAwesome icons and stores them in cache."""
        mode = ctk.get_appearance_mode()
        color = "#333333" if mode == "Light" else "#CCCCCC"

        icon_names = ["copy", "search", "code-branch", "play", "flask", "robot", "brain", "boxes", "user-circle", "cog"]
        for name in icon_names:
            # Bug #1: si el icono se rasteriza a 0x0 se descarta para evitar
            # crear un pixmap inválido (crash X11 `X_CreatePixmap` con 0x0).
            # `CTkImage` evita el aviso de CustomTkinter y escala en HiDPI.
            img = render_ctk_icon(name, fill=color, size=20)
            if img is None:
                img = render_icon(name, fill=color, width=20)
            if img is not None:
                self.icons[name] = img
    
    def _create_tooltip(self, widget, text):
        """Simple tooltip on hover."""
        def on_enter(e):
            widget.configure(text_color=("#000000", "#FFFFFF"))
        
        def on_leave(e):
            widget.configure(text_color=("#333333", "#CCCCCC"))
        
        widget.bind("<Enter>", on_enter)
        widget.bind("<Leave>", on_leave)
    
    def switch_view(self, view):
        """Switch between different views."""
        self.current_view = view
        self.set_active(view)
        
        # Handle view switching
        if view == "explorer":
            self.app.show_explorer()
        elif view == "search":
            self.app.show_search()
        elif view == "source":
            self.app.show_source_control()
        elif view == "run":
            self.app.show_run_debug()
        elif view == "tests":
            self.app.show_tests()
        elif view == "ai":
            self.app.show_ai_assistant()
        elif view == "agent":
            self.app.show_agent()
        elif view == "extensions":
            self.app.show_extensions()
        elif view == "settings":
            self.app.show_settings()
        elif view == "account":
            self.app.show_account()
    
    def set_active(self, view):
        """Set active button highlight."""
        for v, btn in self.buttons.items():
            if v == view:
                btn.configure(
                    fg_color=("#FFFFFF", "#1E1E1E"),
                    border_width=2,
                    border_color=("#007ACC", "#007ACC"),
                    text_color=("#007ACC", "#FFFFFF")
                )
            else:
                btn.configure(
                    fg_color="transparent",
                    border_width=0,
                    text_color=("#333333", "#CCCCCC")
                )


class SearchPanel(ctk.CTkFrame):
    """Search panel for project-wide search."""
    def __init__(self, master, app):
        super().__init__(master, fg_color=("#F3F3F3", "#252526"), corner_radius=0)
        self.app = app
        
        # Header
        header = ctk.CTkFrame(self, height=35, fg_color=("#E8E8E8", "#2D2D2D"), corner_radius=0)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        ctk.CTkLabel(
            header, text="SEARCH",
            font=("Segoe UI", 11, "bold"),
            text_color=("#383838", "#CCCCCC")
        ).pack(side="left", padx=10, pady=8)
        
        # Search input
        search_frame = ctk.CTkFrame(self, fg_color="transparent")
        search_frame.pack(fill="x", padx=10, pady=10)
        
        self.search_entry = ctk.CTkEntry(
            search_frame, placeholder_text="Search",
            height=30, font=("Segoe UI", 11)
        )
        self.search_entry.pack(fill="x", pady=5)
        
        self.replace_entry = ctk.CTkEntry(
            search_frame, placeholder_text="Replace",
            height=30, font=("Segoe UI", 11)
        )
        self.replace_entry.pack(fill="x", pady=5)
        
        # Options variables
        self.match_case_var = tk.BooleanVar(value=False)
        self.match_word_var = tk.BooleanVar(value=False)
        self.use_regex_var = tk.BooleanVar(value=False)
        
        # Options
        options = ctk.CTkFrame(self, fg_color="transparent")
        options.pack(fill="x", padx=10)
        
        ctk.CTkCheckBox(options, text="Match Case", font=("Segoe UI", 10), variable=self.match_case_var).pack(anchor="w")
        ctk.CTkCheckBox(options, text="Match Whole Word", font=("Segoe UI", 10), variable=self.match_word_var).pack(anchor="w")
        ctk.CTkCheckBox(options, text="Use Regular Expression", font=("Segoe UI", 10), variable=self.use_regex_var).pack(anchor="w")
        
        # Search button
        ctk.CTkButton(
            self, text="Search in Files",
            command=self.perform_sidebar_search,
            height=32, font=("Segoe UI", 11)
        ).pack(fill="x", padx=10, pady=10)

    def perform_sidebar_search(self):
        """
        Gathers search terms and options from the sidebar and opens the global search window.
        
        This method extracts the query from the search entry and the state of the 
        configuration checkboxes (case sensitivity, whole word, regex) to initiate
        a project-wide search.
        """
        query = self.search_entry.get()
        if not query:
            return
            
        options = {
            "query": query,
            "case_sensitive": self.match_case_var.get(),
            "whole_word": self.match_word_var.get(),
            "use_regex": self.use_regex_var.get()
        }
        self.app.open_project_search(options)





class ExtensionsPanel(ctk.CTkFrame):
    """Extensions panel."""
    def __init__(self, master):
        super().__init__(master, fg_color=("#F3F3F3", "#252526"), corner_radius=0)
        
        header = ctk.CTkFrame(self, height=35, fg_color=("#E8E8E8", "#2D2D2D"), corner_radius=0)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        ctk.CTkLabel(
            header, text="EXTENSIONS",
            font=("Segoe UI", 11, "bold"),
            text_color=("#383838", "#CCCCCC")
        ).pack(side="left", padx=10, pady=8)
        
        # Search extensions
        ctk.CTkEntry(
            self, placeholder_text="Search Extensions",
            height=30, font=("Segoe UI", 11)
        ).pack(fill="x", padx=10, pady=10)
        
        ctk.CTkLabel(
            self, text="Extension marketplace coming soon...",
            font=("Segoe UI", 10),
            text_color=("#666666", "#999999")
        ).pack(pady=10)


class SettingsWindowBase(ctk.CTkToplevel):
    """Base class for settings dialogs."""
    def __init__(self, master, title, width=400, height=450, scrollable=False):
        super().__init__(master)
        self.title(title)
        self.geometry(f"{width}x{height}")
        self.after(10, self.lift)
        self.resizable(False, False)
        
        # Center window
        self.update_idletasks()
        x = master.winfo_screenwidth() // 2 - width // 2
        y = master.winfo_screenheight() // 2 - height // 2
        self.geometry(f"+{x}+{y}")
        
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # Header
        header = ctk.CTkLabel(self, text=title, font=("Segoe UI", 16, "bold"))
        header.grid(row=0, column=0, padx=20, pady=15, sticky="w")
        
        frame_class = ctk.CTkScrollableFrame if scrollable else ctk.CTkFrame
        self.content_frame = frame_class(self, fg_color="transparent")
        self.content_frame.grid(row=1, column=0, padx=20, pady=(0, 20), sticky="nsew")
        
        # Close button
        btn = ctk.CTkButton(self, text="Cerrar", command=self.destroy, width=100)
        btn.grid(row=2, column=0, pady=(0, 20))


class AppearanceSettingsWindow(SettingsWindowBase):
    """Appearance settings dialog."""
    def __init__(self, master, app):
        super().__init__(master, "Configuración de Apariencia", scrollable=True)
        self.app = app
        
        # Theme
        ctk.CTkLabel(self.content_frame, text="Tema del Editor", font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(10, 5))
        theme_frame = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        theme_frame.pack(fill="x", pady=5)
        
        ctk.CTkButton(
            theme_frame, text="Claro", width=100,
            command=lambda: app.set_theme("light")
        ).pack(side="left", padx=5)
        
        ctk.CTkButton(
            theme_frame, text="Oscuro", width=100,
            command=lambda: app.set_theme("dark")
        ).pack(side="left", padx=5)
        
        # Font family
        ctk.CTkLabel(self.content_frame, text="Fuente del Editor", font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(20, 5))
        preferred_fonts = [
            "Consolas", "JetBrains Mono", "Fira Code", "Cascadia Code",
            "Source Code Pro", "DejaVu Sans Mono", "Menlo", "Monaco", "monospace",
        ]
        current_family = "monospace"
        if hasattr(app, 'settings_panel') and hasattr(app.settings_panel, 'font_family_var'):
            current_family = app.settings_panel.font_family_var.get() or "monospace"
        if current_family not in preferred_fonts:
            preferred_fonts.append(current_family)
        self.font_family_var = ctk.StringVar(value=current_family)
        self.font_family_menu = ctk.CTkComboBox(
            self.content_frame, values=preferred_fonts,
            variable=self.font_family_var,
            command=self.update_font_family,
            state="readonly"
        )
        self.font_family_menu.pack(fill="x", pady=5)

        # Font size
        ctk.CTkLabel(self.content_frame, text="Tamaño de Fuente", font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(20, 5))
        self.font_size_var = tk.IntVar(value=app.settings_panel.font_size_var.get() if hasattr(app, 'settings_panel') else 13)
        self.font_slider = ctk.CTkSlider(
            self.content_frame, from_=8, to=30,
            variable=self.font_size_var,
            command=self.update_font
        )
        self.font_slider.pack(fill="x", pady=5)
        
        # Syntax Highlighting
        ctk.CTkLabel(self.content_frame, text="Resaltado de Sintaxis", font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(20, 5))
        
        all_styles = set(get_all_styles())
        preferred_styles = [
            "monokai", "dracula", "github-dark", "one-dark", "nord",
            "gruvbox-dark", "material", "solarized-dark", "solarized-light",
            "vs", "friendly", "native",
        ]
        styles = [s for s in preferred_styles if s in all_styles]
        current_style = app.settings_panel.style_var.get() if hasattr(app, 'settings_panel') else "monokai"
        if current_style not in styles:
            styles.insert(0, current_style)
        
        self.style_var = ctk.StringVar(value=current_style)
        self.style_menu = ctk.CTkComboBox(
            self.content_frame, values=styles,
            variable=self.style_var,
            command=self.update_style,
            state="readonly"
        )
        self.style_menu.pack(fill="x", pady=5)

    def update_font(self, value):
        family = self.font_family_var.get() if hasattr(self, "font_family_var") else "monospace"
        self.app.update_font_size(int(value), family)
        if hasattr(self.app, 'settings_panel'):
            self.app.settings_panel.font_size_var.set(int(value))
            if hasattr(self.app.settings_panel, 'font_family_var'):
                self.app.settings_panel.font_family_var.set(family)

    def update_font_family(self, choice):
        size = self.font_size_var.get() if hasattr(self, "font_size_var") else 13
        self.app.update_font_size(int(size), choice)
        if hasattr(self.app, 'settings_panel') and hasattr(self.app.settings_panel, 'font_family_var'):
            self.app.settings_panel.font_family_var.set(choice)

    def update_style(self, choice):
        self.app.set_syntax_theme(choice)
        if hasattr(self.app, 'settings_panel'):
            self.app.settings_panel.style_var.set(choice)


class PanelsSettingsWindow(SettingsWindowBase):
    """Panels visibility settings dialog."""
    def __init__(self, master, app):
        super().__init__(master, "Configuración de Paneles", height=300)
        self.app = app
        
        ctk.CTkLabel(self.content_frame, text="Visibilidad de Paneles", font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(10, 5))
        
        self.show_terminal_var = app.settings_panel.show_terminal_var
        self.show_ai_var = app.settings_panel.show_ai_var
        
        ctk.CTkCheckBox(
            self.content_frame, text="Mostrar Terminal",
            variable=self.show_terminal_var,
            command=self.update_panels
        ).pack(anchor="w", pady=10)
        
        ctk.CTkCheckBox(
            self.content_frame, text="Mostrar Panel IA",
            variable=self.show_ai_var,
            command=self.update_panels
        ).pack(anchor="w", pady=10)

    def update_panels(self):
        self.app.settings_panel.update_panels()


class AIModelSettingsWindow(SettingsWindowBase):
    """AI provider and model settings dialog with API key management."""
    
    # Map provider display names to their .env key names
    PROVIDER_KEY_MAP = {
        "Gemini": "GEMINI_API_KEY",
        "OpenAI": "OPENAI_API_KEY",
        "Anthropic": "ANTHROPIC_API_KEY",
        "DeepSeek": "DEEPSEEK_API_KEY",
        "Groq": "GROQ_API_KEY",
        "Ollama": "OLLAMA_API_BASE"
    }
    
    def __init__(self, master, app):
        super().__init__(master, "Configuración de IA", height=520, scrollable=True)
        self.app = app
        self.providers = app.settings_panel.providers
        self.providers.update(load_cached_models())

        from config import config
        self.config = config
        
        # --- Backend ---
        ctk.CTkLabel(self.content_frame, text="Backend de IA", font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(10, 5))
        self.backend_var = app.settings_panel.backend_var
        self.backend_menu = ctk.CTkComboBox(
            self.content_frame,
            values=available_backends(),
            variable=self.backend_var,
            command=self.update_backend,
            state="readonly",
        )
        self.backend_menu.pack(fill="x", pady=5)
        self.backend_status = ctk.CTkLabel(
            self.content_frame,
            text=(
                f"Fallback: ACP → CLI → SDK → LiteLLM "
                f"(activo: {self.backend_var.get()})"
            ),
            font=("Segoe UI", 10),
        )
        self.backend_status.pack(anchor="w", pady=(2, 0))

        # --- Provider ---
        ctk.CTkLabel(self.content_frame, text="Proveedor de IA", font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(15, 5))
        
        self.provider_var = app.settings_panel.provider_var
        self.provider_menu = ctk.CTkComboBox(
            self.content_frame, values=list(self.providers.keys()),
            variable=self.provider_var,
            command=self.on_provider_changed,
            state="readonly"
        )
        self.provider_menu.pack(fill="x", pady=5)

        # --- Model ---
        model_header = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        model_header.pack(fill="x", pady=(15, 5))
        ctk.CTkLabel(model_header, text="Modelo de IA", font=("Segoe UI", 12, "bold")).pack(side="left")
        ctk.CTkButton(
            model_header,
            text="🔄 Refrescar modelos",
            width=150,
            command=self.refresh_models,
        ).pack(side="right")

        self.ai_model_var = app.settings_panel.ai_model_var
        self.ai_model_menu = ctk.CTkComboBox(
            self.content_frame, values=self.providers.get(self.provider_var.get(), []),
            variable=self.ai_model_var,
            command=self.update_ai_model,
            state="readonly"
        )
        self.ai_model_menu.pack(fill="x", pady=5)
        self.model_status = ctk.CTkLabel(self.content_frame, text="Catálogo local de LiteLLM", font=("Segoe UI", 10))
        self.model_status.pack(anchor="w", pady=(2, 0))

        # --- API Key Section (solo aplica a LiteLLM) ---
        self.api_key_frame = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        self.api_key_frame.pack(fill="x")
        self.api_key_label = ctk.CTkLabel(self.api_key_frame, text="API Key", font=("Segoe UI", 12, "bold"))
        self.api_key_label.pack(anchor="w", pady=(15, 5))

        self.api_key_var = ctk.StringVar()
        self.api_key_entry = ctk.CTkEntry(
            self.api_key_frame, textvariable=self.api_key_var,
            placeholder_text="Ingresa tu API Key...",
            show="•", height=32, font=("Consolas", 11)
        )
        self.api_key_entry.pack(fill="x", pady=5)

        key_actions = ctk.CTkFrame(self.api_key_frame, fg_color="transparent")
        key_actions.pack(fill="x", pady=5)

        self.show_key_var = tk.BooleanVar(value=False)
        self.show_key_check = ctk.CTkCheckBox(
            key_actions, text="Mostrar", variable=self.show_key_var,
            command=self._toggle_key_visibility, width=80
        )
        self.show_key_check.pack(side="left")

        self.save_key_btn = ctk.CTkButton(
            key_actions, text="💾 Guardar API Key", width=140,
            command=self._save_api_key
        )
        self.save_key_btn.pack(side="right")

        self.key_status_label = ctk.CTkLabel(
            self.api_key_frame, text="", font=("Segoe UI", 10)
        )
        self.key_status_label.pack(anchor="w", pady=(2, 0))

        self._add_role_selectors()
        self._set_api_key_visibility(not is_opencode_backend(self.backend_var.get()))

        # Load initial state
        self._load_api_key_for_provider(self.provider_var.get())
        self._opencode_catalog = None
        if is_opencode_backend(self.backend_var.get()):
            self._start_opencode_models()

    _ROLE_SETTINGS = (
        ("Nano-Agent", "AGENT_BACKEND"),
        ("Asistencia (explicar/optimizar…)", "ASSISTANT_BACKEND"),
        ("Terminal / tools de IA", "TERMINAL_BACKEND"),
        ("Autocompletado", "AUTOCOMPLETE_BACKEND"),
        ("Generador de snippets", "SNIPPET_BACKEND"),
    )

    def _add_role_selectors(self):
        frame = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        frame.pack(fill="x", pady=(15, 5))
        ctk.CTkLabel(
            frame, text="Backends por función (vacío = global)",
            font=("Segoe UI", 11, "bold"), anchor="w",
        ).pack(fill="x", pady=(0, 4))
        values = ["(global)"] + available_backends()
        self.role_vars = {}
        for label, key in self._ROLE_SETTINGS:
            row = ctk.CTkFrame(frame, fg_color="transparent")
            row.pack(fill="x", pady=2)
            ctk.CTkLabel(row, text=label, width=210, anchor="w").pack(side="left")
            variable = ctk.StringVar(value=self.config.get(key, "") or "(global)")
            ctk.CTkComboBox(
                row, values=values, variable=variable, state="readonly", width=150,
                command=lambda choice, k=key: self._set_role_backend(k, choice),
            ).pack(side="left")
            self.role_vars[key] = variable

    def _set_role_backend(self, key, choice):
        value = "" if choice == "(global)" else str(choice)
        self.config.set(key, value)
        self.config.save()
        # T-125: los clientes ya creados (autocompletado, snippets…) deben
        # refrescar su backend; si no, siguen usando el backend anterior.
        event_bus.emit(Events.AI_BACKEND_CHANGED, key)
        self.model_status.configure(text=f"{key}: {choice or '(global)'}")

    def _set_api_key_visibility(self, visible: bool) -> None:
        """Ocultar la API key cuando el backend usa la cuenta de OpenCode."""
        if visible:
            self.api_key_frame.pack(fill="x")
        else:
            self.api_key_frame.pack_forget()

    def _start_opencode_models(self):
        """Cargar el catálogo de OpenCode en segundo plano."""
        self._set_api_key_visibility(False)
        self._opencode_catalog = None
        self.model_status.configure(text="Cargando modelos de OpenCode…")
        self.provider_menu.configure(values=["Cargando…"])
        self.ai_model_menu.configure(values=[])
        threading.Thread(target=self._fetch_opencode_models, daemon=True).start()
        self._poll_opencode_models()

    def _fetch_opencode_models(self):
        self._opencode_catalog = list_models()

    def _poll_opencode_models(self):
        catalog = self._opencode_catalog
        if catalog is None:
            self.after(100, self._poll_opencode_models)
            return
        if not catalog:
            self.model_status.configure(
                text="⚠️ Sin modelos de OpenCode (¿CLI no disponible?)",
                text_color="#FFCC00",
            )
            return
        providers = sorted(catalog)
        self.provider_menu.configure(values=providers)
        if self.provider_var.get() not in providers:
            self.provider_var.set(providers[0])
        models = catalog.get(self.provider_var.get(), [])
        self.ai_model_menu.configure(values=models)
        if models and self.ai_model_var.get() not in models:
            self.ai_model_var.set(models[0])
        self.model_status.configure(
            text=f"{sum(len(v) for v in catalog.values())} modelos · origen: opencode",
            text_color="#00CC44",
        )
        self.api_key_entry.configure(state="disabled")
        self.show_key_check.configure(state="disabled")
        self.save_key_btn.configure(state="disabled")
        self.key_status_label.configure(text="OpenCode usa su propia autenticación")

    def _restore_litellm_catalog(self):
        """Volver a los proveedores/modelos de LiteLLM al cambiar de backend."""
        self._set_api_key_visibility(True)
        providers = list(self.providers.keys())
        self.provider_menu.configure(values=providers)
        if self.provider_var.get() not in providers:
            self.provider_var.set(providers[0])
        # Reescribe AI_MODEL con un modelo válido para LiteLLM.
        self.app.settings_panel.update_provider_models(self.provider_var.get())
        models = self.providers.get(self.provider_var.get(), [])
        self.ai_model_menu.configure(values=models)
        if self.ai_model_var.get() not in models:
            self.ai_model_var.set(models[0])
        self.model_status.configure(text="Catálogo local de LiteLLM", text_color="#FFCC00")
        self.api_key_entry.configure(state="normal")
        self.show_key_check.configure(state="normal")
        self.save_key_btn.configure(state="normal")
        self._load_api_key_for_provider(self.provider_var.get())

    def refresh_models(self):
        """Refresh the model list from LiteLLM or the provider API."""
        if is_opencode_backend(self.backend_var.get()):
            self._start_opencode_models()
            return
        provider = self.provider_var.get()
        try:
            models, source = catalog_for(provider)
        except Exception as error:
            self.model_status.configure(text=f"❌ {str(error)[:120]}", text_color="#FF5555")
            if hasattr(self.app, "feedback"):
                self.app.feedback.show_error(str(error))
            return

        if models:
            self.providers[provider] = models
            save_cached_models(self.providers)
            self.ai_model_menu.configure(values=models)
            if self.ai_model_var.get() not in models:
                self.ai_model_var.set(models[0])
        self.model_status.configure(
            text=f"{len(models)} modelos · origen: {source}",
            text_color="#00CC44" if source == "live" else "#FFCC00",
        )
        event_bus.emit(
            Events.MODEL_CATALOG_UPDATED,
            {"provider": provider, "source": source, "count": len(models)},
        )
        if hasattr(self.app, "feedback"):
            self.app.feedback.show_success(f"Modelos de {provider} actualizados ({source})")

    def update_backend(self, choice):
        """Persist and activate the selected AI backend."""
        from config import config

        key = str(choice or "litellm").strip().lower()
        self.backend_var.set(key)
        config.set("AI_BACKEND", key)
        if config.save():
            event_bus.emit(Events.AI_BACKEND_CHANGED, key)
            self.backend_status.configure(
                text=f"✅ Backend: {key} (fallback a litellm si falla)",
                text_color="#00CC44",
            )
            if hasattr(self.app, "feedback"):
                self.app.feedback.show_success(f"Backend actualizado: {key}")
            if is_opencode_backend(key):
                self._start_opencode_models()
            else:
                self._restore_litellm_catalog()
        else:
            self.backend_status.configure(text="❌ Error al guardar .env", text_color="#FF5555")
            if hasattr(self.app, "feedback"):
                self.app.feedback.show_error("Error al guardar .env")

    def on_provider_changed(self, provider):
        """Handle provider change: update models and API key field."""
        if is_opencode_backend(self.backend_var.get()) and self._opencode_catalog:
            models = self._opencode_catalog.get(provider, [])
            self.ai_model_menu.configure(values=models)
            if models and self.ai_model_var.get() not in models:
                self.ai_model_var.set(models[0])
            return
        self.app.settings_panel.update_provider_models(provider)
        models = self.providers.get(provider, [])
        self.ai_model_menu.configure(values=models)
        self._load_api_key_for_provider(provider)

    def _load_api_key_for_provider(self, provider):
        """Load the stored API key for the given provider into the entry."""
        env_key = self.PROVIDER_KEY_MAP.get(provider, "")
        
        if provider == "Ollama":
            self.api_key_label.configure(text="Ollama API Base URL")
            self.api_key_entry.configure(placeholder_text="http://localhost:11434", show="")
        else:
            self.api_key_label.configure(text=f"API Key ({provider})")
            self.api_key_entry.configure(placeholder_text="Ingresa tu API Key...")
            if not self.show_key_var.get():
                self.api_key_entry.configure(show="•")
            else:
                self.api_key_entry.configure(show="")
        
        stored_value = self.config.get(env_key, "") if env_key else ""
        self.api_key_var.set(stored_value or "")
        
        # Update status
        if stored_value:
            self.key_status_label.configure(text=f"✅ {env_key} configurada", text_color="#00CC44")
        else:
            self.key_status_label.configure(text=f"⚠️ {env_key} no configurada", text_color="#FFCC00")

    def _toggle_key_visibility(self):
        provider = self.provider_var.get()
        if provider == "Ollama":
            self.api_key_entry.configure(show="")
        elif self.show_key_var.get():
            self.api_key_entry.configure(show="")
        else:
            self.api_key_entry.configure(show="•")

    def _save_api_key(self):
        """Save the API key for the current provider to .env."""
        provider = self.provider_var.get()
        env_key = self.PROVIDER_KEY_MAP.get(provider, "")
        value = self.api_key_var.get().strip()
        
        if not env_key:
            return
            
        if not value:
            from tkinter import messagebox
            messagebox.showwarning("API Key", f"Ingresa una API Key para {provider}.", parent=self)
            return
        
        self.config.set(env_key, value)
        if self.config.save():
            self.key_status_label.configure(text=f"✅ {env_key} guardada correctamente", text_color="#00CC44")
            if hasattr(self.app, 'feedback'):
                self.app.feedback.show_success(f"API Key de {provider} guardada")
        else:
            self.key_status_label.configure(text=f"❌ Error al guardar {env_key}", text_color="#FF5555")

    def update_ai_model(self, choice):
        if is_opencode_backend(self.backend_var.get()):
            # AI_MODEL lo consumen LiteLLM y el fallback: no mezclar el modelo
            # de OpenCode con él.
            selected = str(choice)
            if "/" not in selected:
                selected = f"{self.provider_var.get()}/{selected}"
            self.config.set("OPENCODE_MODEL", selected)
            self.config.save()
            return
        self.app.settings_panel.update_ai_model(choice)


class SettingsPanel(ctk.CTkFrame):
    """Settings panel for editor configuration."""
    def __init__(self, master, app):
        super().__init__(master, fg_color=("#F3F3F3", "#252526"), corner_radius=0)
        self.app = app
        
        header = ctk.CTkFrame(self, height=35, fg_color=("#E8E8E8", "#2D2D2D"), corner_radius=0)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        ctk.CTkLabel(
            header, text="SETTINGS",
            font=("Segoe UI", 11, "bold"),
            text_color=("#383838", "#CCCCCC")
        ).pack(side="left", padx=10, pady=8)
        
        # Variables persist here to maintain state
        self.show_terminal_var = tk.BooleanVar(value=True)
        self.show_ai_var = tk.BooleanVar(value=True)
        self.font_size_var = tk.IntVar(value=13)
        self.font_family_var = ctk.StringVar(value="monospace")
        self.style_var = ctk.StringVar(value="monokai")
        
        self.providers = {
            "Gemini": [
                "gemini-2.5-pro", "gemini-2.5-flash", "gemini-2.0-flash",
                "gemini-2.5-flash-lite", "gemini-1.5-pro", "gemini-1.5-flash"
            ],
            "OpenAI": [
                "gpt-4o", "gpt-4o-mini", "o3-mini", "o1-mini", "gpt-4-turbo", "gpt-3.5-turbo"
            ],
            "Anthropic": [
                "claude-3-7-sonnet-20250219", "claude-3-5-sonnet-20241022",
                "claude-3-5-haiku-20241022", "claude-3-opus-20240229"
            ],
            "DeepSeek": [
                "deepseek-reasoner", "deepseek-chat", "deepseek-coder"
            ],
            "Groq": [
                "llama-3.3-70b-versatile", "llama-3.1-8b-instant",
                "groq/compound", "meta-llama/llama-4-maverick-17b-128e-instruct",
                "meta-llama/llama-guard-4-12b", "qwen/qwen3-32b"
            ],
            "Ollama": [
                "llama3.2", "qwen2.5:14b", "deepseek-coder-v2", "mistral"
            ]
        }
        
        from config import config
        current_full_model = config.get('AI_MODEL', 'gemini/gemini-2.0-flash')
        # Versiones intermedias guardaron el modelo de OpenCode en AI_MODEL;
        # LiteLLM no lo entiende, así que se descarta.
        if current_full_model.startswith("opencode/"):
            current_full_model = 'gemini/gemini-2.0-flash'

        if '/' in current_full_model:
            curr_provider_key, curr_model_name = current_full_model.split('/', 1)
            provider_map = {k.lower(): k for k in self.providers.keys()}
            current_provider = provider_map.get(curr_provider_key.lower(), "Gemini")
        else:
            current_provider = "Gemini"
            curr_model_name = current_full_model

        self.provider_var = ctk.StringVar(value=current_provider)
        self.ai_model_var = ctk.StringVar(value=curr_model_name)
        self.backend_var = ctk.StringVar(value=config.get('AI_BACKEND', 'litellm'))

        # Settings Buttons
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        categories = [
            ("Apariencia", self.open_appearance),
            ("Paneles", self.open_panels),
            ("Configuración de IA", self.open_ai),
            ("Metodología del agente", self.open_methodology),
        ]
        
        for name, cmd in categories:
            btn = ctk.CTkButton(
                btn_frame, text=name, command=cmd,
                height=40, font=("Segoe UI", 12),
                anchor="w", fg_color=("#E0E0E0", "#333333"),
                text_color=("#333333", "#FFFFFF"),
                hover_color=("#D0D0D0", "#404040")
            )
            btn.pack(fill="x", pady=5)

    def open_appearance(self):
        AppearanceSettingsWindow(self.app, self.app).grab_set()

    def open_panels(self):
        PanelsSettingsWindow(self.app, self.app).grab_set()

    def open_ai(self):
        AIModelSettingsWindow(self.app, self.app).grab_set()

    def open_methodology(self):
        workspace_root = os.getcwd()
        if hasattr(self.app, "workspace_manager") and self.app.workspace_manager.folders:
            workspace_root = self.app.workspace_manager.folders[0]
        elif hasattr(self.app, "file_tree") and self.app.file_tree.current_path:
            workspace_root = self.app.file_tree.current_path
        MethodologyWindow(self.app, workspace_root).grab_set()

    def update_provider_models(self, provider):
        models = self.providers.get(provider, [])
        if models:
            self.ai_model_var.set(models[0])
            self.update_ai_model(models[0])

    def update_ai_model(self, choice):
        from config import config
        provider = self.provider_var.get()
        prefix = provider.lower()
        
        if choice.startswith(f"{prefix}/"):
            full_model = choice
        elif "/" in choice and not choice.startswith("models/"):
            # If it already has a provider prefix, but it's not the same prefix
            # e.g., 'groq/compound' chosen under Groq provider or 'qwen/qwen3-32b'
            # LiteLLM needs the specific provider prefix. We'll strip any existing 
            # routing prefixes if it's identical to the litellm provider.
            # But the simplest is just let litellm handle it if it already has a '/'.
            full_model = f"{prefix}/{choice}"
            # Clean up groq/groq/...
            if full_model.startswith("groq/groq/"):
                full_model = full_model.replace("groq/groq/", "groq/")
        else:
             full_model = f"{prefix}/{choice}"

        config.set('AI_MODEL', full_model)
        if config.save():
            if hasattr(self.app, 'feedback'):
                self.app.feedback.show_success(f"Modelo actualizado: {choice}")
        else:
            if hasattr(self.app, 'feedback'):
                self.app.feedback.show_error("Error al guardar .env")

    def update_panels(self):
        show_terminal = self.show_terminal_var.get()
        show_ai = self.show_ai_var.get()
        
        if show_terminal:
            self.app.terminal.grid()
        else:
            self.app.terminal.grid_remove()
            
        if show_ai:
            self.app.gemini_panel.grid()
        else:
            self.app.gemini_panel.grid_remove()

        refresh = getattr(self.app, "_refresh_layout_weights", None)
        if callable(refresh):
            refresh()
