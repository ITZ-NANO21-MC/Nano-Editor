# Diseño corto: popup de snippets, importación VSCode y visibilidad de Settings

**Fecha:** 2026-12-08
**Estado:** propuesto — pendiente de aprobación
**Alcance:** tres cambios pequeños y locales, elegidos por el usuario.

## Intención

1. Arreglar que Esc/Enter no cierran ni confirman el popup de snippets (hay que hacer clic derecho antes).
2. Añadir un botón en la GUI para importar `code-snippets` de VSCode.
3. Hacer que Settings sea fácil de encontrar en la GUI.

## Objetivos / no objetivos

- **Objetivos:** atajos de teclado del popup working sin ratón; importación por diálogo con aviso del número de snippets; Settings descubrible; snippets de usuario visibles en el editor.
- **No objetivos:** marketplace de snippets, editor visual de snippets, cambiar el sistema de temas, tocar los artefactos locales de `.nano/`.

## Restricciones y hallazgos

- `SnippetPopup.show()` llama a `listbox.focus_set()` (`ui/snippet_popup.py:55`); los bindings de `<Return>/<Escape>/<Tab>/<Up>/<Down>` están solo en `CodeEditor` (`core/text_area.py:32-36`). `AICompletionPopup` sí enlaza esas teclas en su Listbox (`ui/ai_completion_popup.py:53-56`): es el patrón a seguir.
- `SnippetManager` es por instancia de `CodeEditor` (`core/text_area.py:55`) y solo llama a `load_builtin()`. Los snippets guardados por IA en `.nano/snippets/<lenguaje>.json` (`ai/snippet_generator.py:85`) **no se cargan** hoy. Sin arreglar esto, el botón de importación parecería no funcionar.
- La barra de actividad tiene ancho fijo de 48 px (`ui/sidebar.py:12`); añadir texto al botón Settings obligaría a rediseñar el ancho.

## Enfoques considerados y decisión

| Cambio | Descartado | Elegido | Por qué |
|---|---|---|---|
| Popup | Quitar `focus_set()` (1 línea, depende del gestor de ventanas) | **B:** bindings en el Listbox + callback al editor y devolución de foco | Patrón ya usado por `AICompletionPopup`; robusto |
| Importar snippets | Entrada en `File`; panel propio «Snippets» | **A:** botón junto a **Tema** en **Extensions** | Reúne importaciones; mínimo código; sigue el patrón de Tema |
| Settings | Etiqueta en el icono de la sidebar | **Entrada `View → Settings...`** | La sidebar es de 48 px; el menú es visible sin rediseñar; se decide así y se puede corregir |

## Diseño

### 1. Popup de snippets

- `SnippetPopup` recibe `on_select(snippet)` y `on_cancel()` y enlaza en su Listbox:
  `<Return>` y `<Tab>` → confirmar; `<Escape>` → ocultar; `<Up>/<Down>` → mover selección.
- Cada handler hace `return "break"`, oculta el popup y devuelve el foco a `text_widget`.
- `CodeEditor.show_snippet_completions()` pasa esos callbacks; se conservan los bindings del editor para el caso sin popup.
- Test TDD (UI, salta sin `DISPLAY`): crear el popup con snippets, disparar `<Escape>` y `<Return>` sobre el Listbox y comprobar ocultado / inserción.

### 2. Botón «Importar snippets»

- `ui/extensions_panel.py`: botón junto a **Tema** que abre `filedialog` (JSON/JSONC).
- `App.import_vscode_snippets()`: usa `SnippetManager.import_vscode_snippets(path)`, guarda el resultado en `.nano/snippets/<lenguaje>.json` y muestra `show_success("N snippets importados")` o `show_error(...)`.
- `CodeEditor.__init__`: además de `load_builtin()`, cargar los archivos de `.nano/snippets/` del workspace.
- Tras la importación, recargar los snippets de usuario en los editores abiertos (mismo mecanismo).
- Tests: importación con JSONC y persistencia; carga de snippets de usuario en el editor.

### 3. Settings visible

- `ui/menu_bar.py`, menú **View**: entrada `("Settings... (Ctrl+,)", app.show_settings)`.

## Archivos a tocar

`ui/snippet_popup.py`, `core/text_area.py`, `ui/extensions_panel.py`, `core/editor_view.py`, `ui/menu_bar.py`, `core/snippets/snippet_manager.py` (o helper de carga), más tests en `tests/`.

## Verificación

- TDD: test que falla antes del fix del popup y pasa después.
- Tests focalizados de snippets y UI bajo `DISPLAY`.
- Suite completa y comprobación manual en la GUI de los tres flujos.
