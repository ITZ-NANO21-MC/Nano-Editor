# Diseño: correcciones de UX del editor (test explorer, árbol, editor y layout)

**Fecha:** 2026-12-12
**Estado:** propuesto
**Origen:** reportes del usuario registrados en conversación; se formalizan como T-091…T-098.

## Intención

Corregir ocho problemas observados al usar el editor: Test Explorer con root obsoleto, árbol de archivos limitado a la última subcarpeta y sin detección de cambios, editor que no recarga archivos modificados externamente, conflicto de `Ctrl+L`, autocompletado lento y popup que no cierra con Esc/Tab, editor que no expande al ocultar paneles, falta de auto-indent/ancho de tab, y sesión que no guarda fuente/apariencia/backends.

## Hallazgos verificados

| Problema | Causa |
|---|---|
| Test Explorer viejo | `ui/test_explorer.py:26` crea `TestRunner(root_dir=os.getcwd())` sin suscribirse a `WORKSPACE_CHANGED` |
| Árbol muestra subcarpeta | `reveal_file()` cambia `current_path`; cambiar de vista no restaura la raíz |
| Árbol no detecta cambios | No hay watcher ni botón de recarga general |
| Editor no recarga | `core/text_area.py` no vigila `mtime` |
| `Ctrl+L` doble | `core/text_area.py:31` (IA) y `core/editor_view.py:274-275` (extraer variable) |
| Editor no se expande | Grid con pesos fijos 70/15/15 en `core/editor_view.py:98-100`; `grid_remove()` no reconfigura |
| Popup autocompletado | `ui/ai_completion_popup.py` tiene Esc/Tab, pero hay que revisar foco (mismo patrón del bug de snippets) |
| Sesión incompleta | `_collect_ui_state()` no guarda `font_family`, modo de apariencia ni backends |

## Decisiones

1. **T-091** `TestExplorer` recrea su `TestRunner` en `WORKSPACE_CHANGED` y refresca.
2. **T-092** Barra de herramientas del explorador con *Nuevo archivo*, *Nueva carpeta* y *Recargar*; polling de `mtime` del workspace (2 s) y `reveal_file()` sin cambiar la raíz del árbol.
3. **T-093** Reloj de archivo: si el archivo abierto cambia en disco y el buffer no está sucio, recargarlo; si está sucio, avisar con opción de recargar/descartar.
4. **T-094** Auditoría de atajos: tabla única en `config`/constantes; remap de autocompletado IA a combinación libre; `Help → Shortcuts` generado desde esa tabla.
5. **T-095** Autocompletado: cómputo en hilo de fondo con sondeo vía `after()` (patrón ya usado en catálogos) y bindings Esc/Tab en el popup con foco correcto.
6. **T-096** Layout: al ocultar/mostrar terminal, panel IA o árbol, reconfigurar pesos del grid para que el editor ocupe el espacio libre.
7. **T-097** Auto-indent al pulsar Enter (mantener indentación y ajustar tras `:`) y tab width fijo de 4 espacios con espacios en vez de tabulaciones.
8. **T-098** Sesión: guardar/restaurar `font_family`, `appearance_mode`, `AI_BACKEND`, `OPENCODE_MODEL` y las cinco claves por función.

## No objetivos

- No reemplazar Jedi ni el motor de resaltado.
- No cambiar el formato de `.nano/tasks.json` ni de `session.json` de forma incompatible (se añaden claves).
- No modificar archivos del usuario sin confirmación (recarga externa).

## Verificación

- Tests con workspace temporal y CLI/árbol falsos.
- Screen tests bajo `DISPLAY` para layout y fuentes.
- Test de round-trip de sesión con las claves nuevas.
