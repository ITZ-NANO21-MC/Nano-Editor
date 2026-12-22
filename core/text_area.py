import threading

import customtkinter
import tkinter
import jedi
from core.syntax_highlighter import SyntaxHighlighter
from core.completion_popup import CompletionPopup
from core.prefix_replacement import current_word_prefix, replace_current_prefix
from core.completion_provider import keyword_suggestions, merge_unique
from core import text_edit_commands as edits
from core.cursor import keep_cursor_visible
from core.indent_guides import apply_indent_guides, visible_start
from core.async_highlighter import AsyncHighlighter
from core.snippets import (
    GLOBAL_SCOPE,
    SnippetManager,
    build_snippet_context,
    language_from_path,
)
from ai.completion import completion_engine
from ui.ai_completion_popup import AICompletionPopup
from ui.snippet_popup import SnippetPopup
from ui.editor_context_menu import EditorContextMenu
from logger import logger


class CodeEditor(customtkinter.CTkTextbox):
    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        self.configure(font=("monospace", 14))
        try:
            self._textbox.configure(tabs=32, undo=True)  # T-097/T-108: 4 columnas ≈ 32 px
        except (AttributeError, tkinter.TclError):
            pass
        self.line_numbers = None
        self._suppress_modified_event = False
        self.on_user_edit = None
        self.highlighter = SyntaxHighlighter(self)
        self.async_highlighter = AsyncHighlighter(delay_ms=300)
        self.bind("<<Modified>>", self.on_text_changed)
        self.bind("<KeyRelease>", self.on_key_release)
        self.bind("<Control-space>", lambda event: self.show_completions())
        self.bind("<Control-Shift-space>", lambda event: self.show_snippet_completions())
        self.bind("<Control-Alt-l>", lambda event: self.show_ai_completions())
        # T-108: comandos de edición repetitivos
        self.bind("<Control-d>", lambda event: self._edit_command("duplicate"))
        self.bind("<Control-Shift-K>", lambda event: self._edit_command("delete_line"))
        self.bind("<Alt-Up>", lambda event: self._edit_command("move_up"))
        self.bind("<Alt-Down>", lambda event: self._edit_command("move_down"))
        self.bind("<Control-Shift-Up>", lambda event: self._edit_command("copy_up"))
        self.bind("<Control-Shift-Down>", lambda event: self._edit_command("copy_down"))
        self.bind("<Control-Alt-Return>", lambda event: self._edit_command("insert_below"))
        self.bind("<Control-Shift-Return>", lambda event: self._edit_command("insert_above"))
        self.bind("<Control-slash>", lambda event: self._edit_command("comment"))
        self.bind("<Shift-Tab>", lambda event: self._edit_command("outdent"))
        self.bind("<BackSpace>", self._on_smart_backspace)
        self.bind("<Control-z>", lambda event: self._edit_command("undo"))
        self.bind("<Control-y>", lambda event: self._edit_command("redo"))
        self.bind("<Up>", lambda event: self._on_completion_up(event))
        self.bind("<Down>", lambda event: self._on_completion_down(event))
        self.bind("<Return>", lambda event: self._on_completion_select(event))
        self.bind("<Tab>", lambda event: self._on_completion_select(event))
        self.bind("<Escape>", self._on_completion_hide)
        self.bind("<KeyPress>", self._on_key_press_ghost_clear)
        self.bind("<Button-1>", self._on_click_ghost_clear)
        self.bind("<Button-3>", self._show_context_menu)
        
        # Vincular eventos de scroll del mouse y configuración
        self.bind("<MouseWheel>", self._on_mousewheel)
        self.bind("<Button-4>", self._on_mousewheel)  # Linux scroll up
        self.bind("<Button-5>", self._on_mousewheel)  # Linux scroll down
        self.bind("<Configure>", self._on_configure)
        
        # Vincular al frame principal para capturar eventos cuando el mouse está sobre números de línea
        if self.master:
            self.master.bind("<MouseWheel>", self._forward_mousewheel)
            self.master.bind("<Button-4>", self._forward_mousewheel)
            self.master.bind("<Button-5>", self._forward_mousewheel)
        
        self.file_path = None
        self.completion_popup = None
        self._completion_generation = 0
        self._completion_poll_after = None
        self._completion_payload = None
        self.snippet_popup = None
        self.context_menu = None
        self.snippet_manager = SnippetManager()
        self.snippet_manager.load_builtin()
        self._snippet_tags: list[str] = []
        self._snippet_tabstop_index = 0
        
        
        # Ghost Text Manager
        from ai.ghost_text import GhostTextManager
        self.ghost_manager = GhostTextManager(self)
        
        # Interceptar yscrollcommand del underlying widget para sincronización perfecta
        self.after(100, self._intercept_yscroll)
        
    def _intercept_yscroll(self):
        """Intercept the textbox's yscrollcommand to catch ALL scrolling events (keyboard, dragging, mousewheel)."""
        try:
            original_yscroll = self._textbox.cget("yscrollcommand")
            
            def _yscroll(*args):
                if original_yscroll:
                    if isinstance(original_yscroll, str):
                        self.tk.call(original_yscroll, *args)
                    else:
                        original_yscroll(*args)
                # Sincronizar números de línea inmediatamente
                if self.line_numbers:
                    self.line_numbers.redraw()
                    
            self._textbox.configure(yscrollcommand=_yscroll)
            
            # Asegurar que arrastrar el scrollbar redibuje también
            if hasattr(self, '_scrollbar') and self._scrollbar:
                self._scrollbar.configure(command=self.yview)
                
        except Exception as e:
            logger.error(f"Error in _intercept_yscroll: {e}")

        
    def _configure_scrollbar_sync(self):
        """Configure the internal scrollbar to sync with line numbers."""
        # CTkTextbox tiene un atributo _scrollbar interno
        if hasattr(self, '_scrollbar') and self._scrollbar:
            # Guardar el comando original (que mueve el texto)
            self._original_scrollbar_command = self._scrollbar.cget("command")
            # Reemplazar con nuestro comando que mueve ambos
            self._scrollbar.configure(command=self._on_scrollbar_scroll)
        else:
            # Reintentar si el widget aún no está totalmente listo
            self.after(100, self._try_find_scrollbar)

    def _try_find_scrollbar(self):
        """Try to find the scrollbar widget among children."""
        for child in self.winfo_children():
            if "scrollbar" in str(child).lower():
                self._original_scrollbar_command = child.cget("command")
                child.configure(command=self._on_scrollbar_scroll)
                break

    def _on_scrollbar_scroll(self, *args):
        """Handle scrollbar movement to sync line numbers."""
        # Llamar al comando original para mover el texto
        if hasattr(self, '_original_scrollbar_command') and self._original_scrollbar_command:
            self._original_scrollbar_command(*args)
        
        # Sincronizar números de línea inmediatamente
        self._sync_line_numbers()

    def _on_mousewheel(self, event):
        """Handle mouse wheel scrolling with line number sync."""
        try:
            scroll_delta = 0
            if event.num == 4: scroll_delta = -1
            elif event.num == 5: scroll_delta = 1
            elif hasattr(event, 'delta'):
                scroll_delta = -1 if event.delta > 0 else 1
            
            if scroll_delta != 0:
                self.yview_scroll(scroll_delta, "units")
                self._sync_line_numbers()
            return "break"
        except Exception:
            return "break"

    def _forward_mousewheel(self, event):
        """Forward mouse wheel events from parent widget."""
        self._on_mousewheel(event)
        return "break"

    def _on_configure(self, event):
        """Redraw line numbers when widget is resized."""
        if self.line_numbers:
            self.line_numbers.redraw()
            self._sync_line_numbers()

    def _sync_line_numbers(self):
        """Sync line numbers position with text widget."""
        if self.line_numbers:
            try:
                # Force redraw which places numbers at correct visible coordinates
                self.line_numbers.redraw()
            except tkinter.TclError:
                pass


    def _on_completion_up(self, event):
        if self.snippet_popup and self.snippet_popup.winfo_viewable():
            self.snippet_popup.move_selection(-1)
            return "break"
        if self.completion_popup and self.completion_popup.winfo_viewable():
            self.completion_popup.move_selection(-1)
            return "break"

    def _on_completion_down(self, event):
        if self.snippet_popup and self.snippet_popup.winfo_viewable():
            self.snippet_popup.move_selection(1)
            return "break"
        if self.completion_popup and self.completion_popup.winfo_viewable():
            self.completion_popup.move_selection(1)
            return "break"

    def _on_completion_select(self, event):
        if self.snippet_popup and self.snippet_popup.winfo_viewable():
            snippet = self.snippet_popup.confirm_selection()
            self.snippet_popup = None
            if snippet is not None:
                self._insert_snippet(snippet)
            self.focus_set()
            return "break"

        if self.completion_popup and self.completion_popup.winfo_viewable():
            self.completion_popup.confirm_selection()
            self.completion_popup = None
            return "break"

        if self._snippet_tags:
            if event.keysym == "Tab":
                self._next_snippet_tabstop()
            else:
                self._clear_snippet_tabstops()
            return "break"
            
        if self.ghost_manager.active:
            self.ghost_manager.accept()
            return "break"

        # T-097: sin popup activo, Enter auto-indenta y Tab inserta 4 espacios.
        if event.keysym == "Return":
            return self._auto_indent_newline()
        if event.keysym == "Tab":
            try:
                if self.tag_ranges("sel"):
                    edits.indent_selection(self)
                else:
                    self.insert(tkinter.INSERT, "    ")
            except tkinter.TclError:
                pass
            return "break"

    def _auto_indent_newline(self) -> str:
        """Insertar salto de línea conservando (o aumentando) la indentación."""
        try:
            if self.tag_ranges("sel"):
                self.delete("sel.first", "sel.last")
            line, _col = map(int, self.index(tkinter.INSERT).split("."))
            text = self.get(f"{line}.0", f"{line}.end")
            leading = text[: len(text) - len(text.lstrip(" \t"))]
            indent = leading.replace("\t", "    ")
            if text.rstrip().endswith(":"):
                indent += "    "
            self.insert(tkinter.INSERT, "\n" + indent)
            keep_cursor_visible(self)
        except (ValueError, tkinter.TclError):
            return "break"
        return "break"

    def reset_undo_stack(self) -> None:
        """Limpiar el historial tras una carga programática (T-122)."""
        edits.reset_undo_stack(self)

    def _on_smart_backspace(self, event):
        """T-123: un Retroceso recorre un nivel de indentación."""
        if edits.smart_backspace(self):
            return "break"

    def _edit_command(self, name: str) -> str:
        """Ejecuta un comando de edición de T-108."""
        try:
            if name == "undo":
                self._textbox.edit_undo()
            elif name == "redo":
                self._textbox.edit_redo()
            elif name == "duplicate":
                edits.duplicate_line(self)
            elif name == "delete_line":
                edits.delete_line(self)
            elif name == "move_up":
                edits.move_line(self, -1)
            elif name == "move_down":
                edits.move_line(self, 1)
            elif name == "copy_up":
                edits.copy_line(self, -1)
            elif name == "copy_down":
                edits.copy_line(self, 1)
            elif name == "insert_below":
                edits.insert_line(self)
            elif name == "insert_above":
                edits.insert_line(self, above=True)
            elif name == "comment":
                from core.snippets import language_from_path
                edits.toggle_comment(self, language_from_path(self.file_path) or "python")
            elif name == "indent":
                edits.indent_selection(self, outdent=False)
            elif name == "outdent":
                edits.indent_selection(self, outdent=True)
        except (tkinter.TclError, ValueError, AttributeError):
            pass
        return "break"

    def _hide_context_menu(self) -> None:
        """Ocultar y soltar el menú contextual activo (T-112)."""
        menu = self.context_menu
        self.context_menu = None
        if menu is not None:
            menu.destroy()

    def _show_context_menu(self, event, page: int = 0):
        try:
            # El menú actúa sobre la línea señalada, no sobre el cursor anterior.
            self._textbox.mark_set(tkinter.INSERT, f"@{event.x},{event.y}")
            # T-112: cerrar el menú anterior antes de abrir otro.
            self._hide_context_menu()
            self.context_menu = EditorContextMenu(
                self, page=page, on_repage=self._repage_context_menu,
            )
            self.context_menu.show(event.x_root, event.y_root)
        except Exception:
            pass
        return "break"

    def _repage_context_menu(self, x: int, y: int, page: int) -> None:
        """Reabrir el menú contextual en otra página (T-111/T-112)."""
        try:
            self._hide_context_menu()
            self.context_menu = EditorContextMenu(
                self, page=page, on_repage=self._repage_context_menu,
            )
            self.context_menu.show(x, y)
        except Exception:
            pass

    def _on_completion_hide(self, event):
        # T-116: este binding devuelve "break" y el Escape no alcanza el
        # binding global del toplevel; cerrar aquí el desplegable activo.
        try:
            from ui.menu_bar import dismiss_active
            dismiss_active(self.winfo_toplevel())
        except Exception:
            pass
        # T-112: Esc cierra primero el menú contextual.
        if self.context_menu:
            self._hide_context_menu()
            return "break"
        # Invalidar también si el worker de Jedi sigue en vuelo (aún no hay popup).
        self._invalidate_completions()
        if self.snippet_popup:
            self.snippet_popup.hide()
            self.snippet_popup = None
            return "break"
        if self.completion_popup:
            self.completion_popup.hide()
            self.completion_popup = None
            return "break"
        if self._snippet_tags:
            self._clear_snippet_tabstops()
            return "break"
            
        if self.ghost_manager.active:
            self.ghost_manager.clear()
            return "break"

    def _on_key_press_ghost_clear(self, event):
        """Clear ghost text when user starts typing a new character."""
        # Ignore modifier keys, navigation, and special keys that have their own handlers
        ignored_keys = ("Shift_L", "Shift_R", "Control_L", "Control_R", "Alt_L", "Alt_R",
                        "Caps_Lock", "Escape", "Tab", "Return", "Up", "Down", "Left", "Right",
                        "Home", "End", "Page_Up", "Page_Down", "Insert", "Delete",
                        "F1", "F2", "F3", "F4", "F5", "F6", "F7", "F8", "F9", "F10", "F11", "F12")
        
        if event.keysym in ignored_keys:
            return  # Let other handlers deal with these
        
        if self.ghost_manager.active:
            self.ghost_manager.clear()
        # Don't return "break" - let the character be inserted

    def _on_click_ghost_clear(self, event):
        """Clear ghost text and dismiss the context menu on a left click."""
        if self.context_menu:
            self._hide_context_menu()
        if self.ghost_manager.active:
            self.ghost_manager.clear()
        # Don't return "break" - let the click proceed normally

    def on_key_release(self, event):
        try:
            # Hide popup on most keys, but not navigation/selection keys
            navigation_keys = ("Up", "Down", "Return", "Tab", "Escape",
                               "Control_L", "Control_R", "Shift_L", "Shift_R", "Alt_L", "Alt_R")
            # T-115: Ctrl(+Shift)+Space es un comando que abre el popup de
            # snippets/completions. Su KeyRelease no es un carácter escrito:
            # tratarlo como tal re-filtraría con un prefijo vacío y cerraría el
            # popup en el mismo instante en que se abre.
            command_space = event.keysym == "space" and bool(event.state & 0x4)
            if (event.keysym not in navigation_keys and not command_space
                    and self._completion_poll_after):
                # El usuario escribió mientras Jedi calculaba: descartar ese resultado.
                self._invalidate_completions()
            if event.keysym not in navigation_keys and not command_space:
                # VS Code style: mantener el popup abierto y re-filtrar (T-102).
                # Con prefijo vacío (espacio/puntuación) no se reabre un popup
                # oculto con resultados obsoletos.
                prefix = self._current_word_prefix()
                if self.snippet_popup:
                    if prefix and self.snippet_popup.filter(prefix.lower()):
                        self.snippet_popup.show()
                    else:
                        self.snippet_popup.hide()
                if self.completion_popup:
                    if prefix and self.completion_popup.filter(prefix):
                        self.completion_popup.show()
                    else:
                        self.completion_popup.hide()

            # Ghost Text Logic: Clear on typing, start timer
            if self.ghost_manager.active and event.char and event.keysym not in ("Return", "Tab", "Escape"):
                self.ghost_manager.clear()
            
            self.ghost_manager.cancel_timer()
            
            if (not (self.completion_popup and self.completion_popup.winfo_viewable())
                    and not (self.snippet_popup and self.snippet_popup.winfo_viewable())
                    and not self._snippet_tags
                    and event.keysym not in ("Up", "Down", "Left", "Right", "Return", "Escape", "Tab", "Control_L", "Control_R")):
                # Wait 1.5s before requesting ghost text
                self.ghost_manager.schedule_request()

            # Trigger completions automatically
            if event.keysym == 'period':
                self.show_completions()
            elif (event.keysym == 'space' and event.state & 0x4
                    and not event.state & 0x1):  # Ctrl+Space, no Ctrl+Shift+Space (T-110)
                self.show_completions()
        except Exception:
            pass

    def set_line_numbers(self, line_numbers):
        self.line_numbers = line_numbers

    def on_text_changed(self, *args):
        if getattr(self, "_suppress_modified_event", False):
            return
        try:
            if self.line_numbers:
                self.line_numbers.redraw()

            if self.edit_modified():
                # Solo la ventana visible: recorrer miles de líneas en cada
                # pulsación haría el editor perceptiblemente lento.
                apply_indent_guides(self, max_lines=120, start_line=visible_start(self))
                self.highlight_text_async()
                self.edit_modified(False)
                if callable(getattr(self, "on_user_edit", None)):
                    self.on_user_edit()
        except tkinter.TclError:
            pass

    def highlight_text(self, *args):
        if self.file_path:
            self.highlighter.highlight(self.file_path)
            
    def set_syntax_theme(self, theme_name):
        """Update syntax highlighting theme."""
        print(f"[DEBUG] CodeEditor: Updating highlighter with theme: {theme_name}")
        self.highlighter = SyntaxHighlighter(self, style=theme_name)
        if self.file_path:
            self.highlight_text()
    
    def highlight_text_async(self):
        """Async highlighting with debouncing."""
        if not self.file_path:
            return
        
        text = self.get("1.0", "end-1c")
        self.async_highlighter.highlight_async(
            text,
            self.file_path,
            self._apply_highlighting
        )
    
    def _apply_highlighting(self, tokens):
        """Apply highlighting tokens in main thread."""
        def on_done():
            # Re-apply ghost tag priority if active
            if self.ghost_manager.active:
                try:
                    self.tag_raise("ghost")
                except tkinter.TclError:
                    pass
        
        self.after(0, lambda: self.highlighter.apply_tokens(tokens, on_done))

    def _invalidate_completions(self) -> None:
        """Descartar cualquier petición de Jedi en vuelo."""
        self._completion_generation += 1
        self._completion_payload = None
        if self._completion_poll_after:
            try:
                self.after_cancel(self._completion_poll_after)
            except Exception:
                pass
            self._completion_poll_after = None

    def show_completions(self, event=None):
        """Calcular completions de Jedi en segundo plano (T-095)."""
        try:
            if self.completion_popup:
                self.completion_popup.hide()
                self.completion_popup = None
            # T-110: los dos popups son mutuamente excluyentes.
            if self.snippet_popup:
                self.snippet_popup.hide()
                self.snippet_popup = None

            self._invalidate_completions()
            generation = self._completion_generation

            code = self.get("1.0", "end-1c")
            cursor_pos = self.index(customtkinter.INSERT)
            line, col = map(int, cursor_pos.split('.'))
            prefix = current_word_prefix(self)
            language = language_from_path(self.file_path) or "python"

            self._completion_payload = None

            def worker():
                try:
                    script = jedi.Script(code, path=self.file_path or "temp.py")
                    result = list(script.complete(line=line, column=col))
                except Exception:
                    result = []
                # T-100: añadir keywords del lenguaje (Jedi solo cubre Python).
                result = merge_unique(result, keyword_suggestions(language, prefix))
                # Publicación atómica: un único objeto con su generación.
                # El sondeo comprueba la generación antes de usarlo.
                if generation == self._completion_generation:
                    self._completion_payload = (generation, result)

            threading.Thread(target=worker, daemon=True).start()
            self._poll_completions(generation)
        except (tkinter.TclError, ValueError, AttributeError):
            pass
        except Exception:
            pass

    def _poll_completions(self, generation: int) -> None:
        """Sondear el resultado del hilo desde el hilo de la UI."""
        if generation != self._completion_generation:
            return
        payload = getattr(self, "_completion_payload", None)
        if payload is None or payload[0] != generation:
            self._completion_poll_after = self.after(
                20, lambda: self._poll_completions(generation)
            )
            return
        self._completion_poll_after = None
        completions = payload[1] or []
        try:
            # T-110: un resultado en vuelo no debe aparecer sobre los snippets.
            if (completions and not self.completion_popup
                    and not (self.snippet_popup and self.snippet_popup.winfo_viewable())):
                self.completion_popup = CompletionPopup(self.master, self, completions)
                self.completion_popup.show()
        except (tkinter.TclError, AttributeError):
            pass

    def show_ai_completions(self, event=None):
        """Request AI completions and display them in a popup."""
        try:
            logger.info("AI Completion requested via shortcut")
            # Get current code and cursor position
            code = self.get("1.0", "end-1c")
            cursor_pos = self.index(customtkinter.INSERT)
            line, col = map(int, cursor_pos.split('.'))

            # Callback to handle suggestions
            def _callback(suggestions):
                logger.info(f"AI Completion callback received {len(suggestions)} suggestions")
                def _show():
                    # Compute screen coordinates for popup
                    bbox = self.bbox(customtkinter.INSERT)
                    if not bbox:
                        return
                    x = self.winfo_rootx() + bbox[0]
                    y = self.winfo_rooty() + bbox[1] + bbox[3]
                    
                    # El callback reemplaza el prefijo si la sugerencia lo
                    # incluye; si no, añade la continuación sin borrar lo
                    # tecleado (T-099).
                    popup = AICompletionPopup(
                        self.master,
                        self,
                        self._accept_completion
                    )
                    popup.show(suggestions, x, y)
                
                # Ensure UI updates happen in main thread
                self.after(0, _show)

            # Request completion from engine (asynchronous)
            completion_engine.request_completion(
                code=code,
                cursor_line=line,
                cursor_col=col,
                file_path=self.file_path,
                callback=_callback,
            )
        except Exception:
            pass  # Silently ignore errors

    def _current_word_prefix(self) -> str:
        return current_word_prefix(self)

    def _replace_current_prefix(self, text: str) -> None:
        """Reemplaza el prefijo escrito por la sugerencia aceptada."""
        replace_current_prefix(self, text)

    def _accept_completion(self, text: str) -> None:
        """Inserta una sugerencia respetando el contrato del motor de IA.

        El motor devuelve texto para insertar *después* del cursor. Si la
        sugerencia trae la palabra completa, se reemplaza el prefijo; si es
        una continuación, se añade sin borrar lo tecleado (T-099).
        """
        prefix = self._current_word_prefix()
        if prefix and text.startswith(prefix):
            self._replace_current_prefix(text)
        else:
            self.insert(tkinter.INSERT, text)

    def show_snippet_completions(self, event=None):
        """Muestra el popup de snippets disponibles para el lenguaje activo."""
        try:
            if self.snippet_popup:
                self.snippet_popup.hide()
                self.snippet_popup = None
            if self.completion_popup:
                self.completion_popup.hide()
                self.completion_popup = None
            # T-110: descartar cualquier cómputo de Jedi en vuelo para que no
            # publique su popup después de abrir este.
            self._invalidate_completions()

            prefix = self._current_word_prefix().lower()
            language = language_from_path(self.file_path) or "python"
            snippets = [
                snippet
                for snippet in self.snippet_manager.all(language)
                if snippet.prefix.lower().startswith(prefix)
            ]
            snippets.extend(
                snippet
                for snippet in self.snippet_manager.all(GLOBAL_SCOPE)
                if snippet.prefix.lower().startswith(prefix)
            )
            if not snippets:
                return

            self.snippet_popup = SnippetPopup(
                self.master, self, snippets,
                on_select=self._on_snippet_selected,
                on_cancel=self._on_snippet_cancelled,
            )
            self.snippet_popup.show()
        except (ValueError, tkinter.TclError):
            pass

    def _on_snippet_selected(self, snippet) -> None:
        """Insertar el snippet elegido y devolver el foco al editor."""
        self.snippet_popup = None
        self._insert_snippet(snippet)
        self.focus_set()

    def _on_snippet_cancelled(self) -> None:
        """Cerrar el popup sin insertar y devolver el foco al editor."""
        self.snippet_popup = None
        self.focus_set()

    def _insert_snippet(self, snippet):
        try:
            line, col = map(int, self.index(customtkinter.INSERT).split('.'))
            replace_current_prefix(self, "")
            insert_point = self.index(customtkinter.INSERT)
            code = self.get("1.0", "end-1c")
            context = build_snippet_context(self.file_path, code, line)
            expansion = self.snippet_manager.expand(snippet, variables=context)
            self.insert(customtkinter.INSERT, expansion.text)

            self._snippet_tags = []
            for placeholder_index, spans in expansion.tabstops.items():
                for occurrence, span in enumerate(spans):
                    tag = f"snippet_{placeholder_index}_{occurrence}"
                    start = self.index(f"{insert_point}+{span.start}c")
                    end = self.index(f"{insert_point}+{span.end}c")
                    self.tag_add(tag, start, end)
                    self._snippet_tags.append(tag)
            self._snippet_tabstop_index = 0
            self._focus_snippet_tabstop()
        except (ValueError, tkinter.TclError):
            pass

    def _focus_snippet_tabstop(self) -> None:
        try:
            while self._snippet_tabstop_index < len(self._snippet_tags):
                tag = self._snippet_tags[self._snippet_tabstop_index]
                ranges = self.tag_ranges(tag)
                if ranges:
                    start, end = ranges[0], ranges[1]
                    self.tag_remove("sel", "1.0", "end")
                    self.tag_add("sel", start, end)
                    self.mark_set(customtkinter.INSERT, end)
                    self.see(start)
                    return
                self._snippet_tabstop_index += 1
            self._clear_snippet_tabstops()
        except (IndexError, tkinter.TclError):
            self._clear_snippet_tabstops()

    def _next_snippet_tabstop(self) -> None:
        self._snippet_tabstop_index += 1
        self._focus_snippet_tabstop()

    def _clear_snippet_tabstops(self) -> None:
        try:
            for tag in self._snippet_tags:
                self.tag_remove(tag, "1.0", "end")
        except tkinter.TclError:
            pass
        self._snippet_tags = []
        self._snippet_tabstop_index = 0
        try:
            self.tag_remove("sel", "1.0", "end")
        except tkinter.TclError:
            pass

    def yview(self, *args):
        """Override yview to synchronize with line numbers."""
        try:
            # Mover el texto primero
            result = super().yview(*args)
            
            # Sincronizar números de línea DINÁMICAMENTE
            if self.line_numbers and args:
                # Forzar redibujado inmediato utilizando las coordenadas dline
                self.line_numbers.redraw()
            
            return result
        except tkinter.TclError:
            return (0.0, 1.0)

    def yview_scroll(self, number, what):
        """Override yview_scroll for better synchronization."""
        try:
            super().yview_scroll(number, what)
            # Actualizar números de línea inmediatamente después del scroll
            if self.line_numbers:
                self.after(10, self._sync_line_numbers)
        except tkinter.TclError:
            pass
