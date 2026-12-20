# Especificación: correcciones de editor y enrutamiento de IA (2026-12-18)

## Contexto

Incidencias observadas al editar `MantenimientoEquipos_OCP.py` con el backend
OpenCode activo. Se agrupan en siete tareas secuenciales (T-121 … T-127).

## Requisitos

### T-121 — El scroll acompaña al cursor

- Al insertar un salto de línea (Enter) se debe llamar explícitamente a
  `see(INSERT)` y sincronizar los números de línea.
- Derivado: `core/cursor.py::keep_cursor_visible(widget)` con test unitario y
  prueba real bajo `DISPLAY`.

### T-122 — Deshacer seguro

- Cargar un archivo o cambiar de pestaña son escrituras **programáticas**: no
  deben quedar en la pila de undo de Tk.
- `CodeEditor.reset_undo_stack()` llama a `edit_reset()` tras esas cargas.
- `Ctrl+Z` sin historial no modifica el contenido (TclError ya se silencia).
- Una pestaña `Untitled` sin contenido no puede restaurar el archivo anterior.

### T-123 — Backspace por niveles de indentación

- `core/text_edit_commands.py::smart_backspace(widget, indent_size=4)`.
- Si el prefijo de la línea es solo whitespace, Retroceso borra **hasta el
  anterior tab stop** (máximo 4 columnas, contando `\t` como 4).
- Si el cursor está en la columna 0 de una línea indentada, Retroceso quita un
  nivel de indentación en lugar de unir con la línea anterior.
- Con selección activa se delega al borrado por defecto.

### T-124 — Guías visuales de indentación

- `core/indent_guides.py` etiqueta con `relief="groove", borderwidth=1` el
  carácter de whitespace situado en cada columna de indentación (0, 4, 8, …).
- Se aplica al cambiar el texto y al cargar una pestaña; se limita a 2000
  líneas para no penar archivos grandes.
- No altera el contenido guardado ni los colores de sintaxis.

### T-125 — Backend y modelo por función

- `AIClient.backend_for(role)` guarda `client.role`.
- `AIClient.resolve_model(role=None)` consulta `AUTOCOMPLETE_MODEL`,
  `SNIPPET_MODEL`, etc.; si no hay override, usa `OPENCODE_MODEL` cuando el
  backend efectivo es OpenCode y `AI_MODEL` en caso contrario.
- `AIAssistant` y `ai.snippet_generator` usan `resolve_model()` del cliente
  inyectado, nunca la configuración global a ciegas.
- `SettingsPanel._set_role_backend()` persiste y emite `AI_BACKEND_CHANGED`
  para que los clientes ya creados refresquen su backend.

### T-126 — Ninguna excepción en el autocompletado

- `completion._ERROR_TEXT_PATTERNS` incluye `badrequest`, `litellm`,
  `provider not provided`, `⚠️`, `🚫`, `❌`, `⏳` y `docs.litellm.ai`.
- El fallback a LiteLLM nunca recibe un modelo `opencode/…`: se sustituye por
  un modelo válido (`AI_MODEL` o `gemini/gemini-2.0-flash`).

### T-127 — Sesión con tipografía y backends por función

- `session.json` añade en `ui`: `font_family`, `font_size`, `ai` con
  `{backend, model}` global y por rol (`agent`, `assistant`, `terminal`,
  `autocomplete`, `snippet`).
- La restauración aplica la fuente con `App.update_font_size(size, family)` y
  vuelca los valores de IA a `config` emitiendo `AI_BACKEND_CHANGED`.

## Verificación

Cada tarea: test(s) rojo → cambio mínimo → test en verde → `delivery-guard` →
dossier de 7 líneas → commit. Suite completa al cierre de la ola.
