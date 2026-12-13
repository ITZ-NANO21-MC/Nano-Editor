# Diseño: comandos de edición repetitivos y menú contextual del editor

**Fecha:** 2026-12-13
**Estado:** propuesto
**Origen:** el usuario reportó que solo existen pegar/copiar/cortar y que el clic derecho no muestra el menú de opciones estándar.

## Intención

Ampliar las operaciones de edición típicas de VS Code (deshacer/rehacer, duplicar/eliminar/mover línea, comentar, insertar línea, indentar) y añadir un menú contextual en el editor con esas acciones y las de IA ya existentes.

## Hallazgos verificados

- `core/editor_view.py:280-283` solo enlaza `Ctrl+A/C/X/V` en el área de texto; además están `F2` (renombrar), `Ctrl+E` (extraer método), `Ctrl+L` (extraer variable) y `Ctrl+M` (mover a archivo).
- `core/text_area.py` no configura `undo=True` y no hay bindings ni llamadas `undo()/redo()` en `core/` ni `ui/`; Deshacer/Rehacer no funcionan hoy.
- No existen `Ctrl+D` (duplicar), `Ctrl+Shift+K` (eliminar línea), `Alt+Arriba/Abajo` (mover línea), `Ctrl+/` (comentar) ni `Ctrl+Enter` (insertar línea).
- `Tab` está enlazado a `_on_completion_select` en `core/text_area.py:35`, así que la indentación con Tab/Shift+Tab debe respetar el popup (T-102).
- El editor no enlaza `<Button-3>`: no hay menú contextual. `ui/menu_bar.py:171` usa `tk_popup`, pero es el desplegable de la propia barra, no del área de texto.
- T-094 (auditoría de atajos) creará la tabla central: los atajos nuevos deben registrarse ahí para evitar conflictos (`Ctrl+Shift+D` ya es debug, `Ctrl+L` ya está auditado por T-094).

## Decisiones

1. **T-108 — Comandos de edición**:
   - Habilitar `undo=True` en el widget de texto y enlazar `Ctrl+Z` / `Ctrl+Shift+Z` (y `Ctrl+Y` como alias).
   - Añadir operaciones sobre línea/selección: duplicar (`Ctrl+D`), eliminar línea (`Ctrl+Shift+K`), mover arriba/abajo (`Alt+Up`/`Alt+Down`), copiar línea arriba/abajo (`Ctrl+Shift+Up`/`Ctrl+Shift+Down`), insertar línea debajo/arriba (`Ctrl+Enter`/`Ctrl+Shift+Enter`), alternar comentario (`Ctrl+/`), indentar/desindentar selección (`Tab`/`Shift+Tab` solo cuando no hay popup).
   - Implementarlas en `core/text_edit_commands.py` como funciones puras sobre `(text, index)` para poder testearlas sin UI; `CodeEditor` solo enlaza y aplica.
   - Registrar todos los atajos en la tabla central de T-094 y generar la ayuda de Shortcuts desde esa tabla.
2. **T-109 — Menú contextual**:
   - `ui/editor_context_menu.py`: menú Tk en `<Button-3>` sobre el área de texto, posicionado en el clic, con: Deshacer/Rehacer, Cortar/Copiar/Pegar, Seleccionar todo, Duplicar/Eliminar/Mover línea, Comentar/Descomentar, Ir a definición (F12), Buscar referencias, Renombrar (F2), Extraer método/variable, Autocompletado (Ctrl+Space), Snippets (Ctrl+Shift+Space) y acciones IA (Explicar/Fix/Docstring).
   - El menú **llama a los mismos comandos** que los atajos (una sola implementación en `core/text_edit_commands.py` + callbacks del editor), no duplica lógica.
   - Debe desuscribirse al destruir el widget y no interferir con el popup de autocompletado (si hay popup abierto, el clic derecho lo cierra primero).

## No objetivo

- No implementar multicursor (pertenece a Fase 4 del roadmap).
- No cambiar atajos ya auditados por T-094 sin pasar por esa tarea.
- No añadir dependencias.

## Arquitectura

```
Tabla central (T-094) ──┬─ atajos → CodeEditor → core/text_edit_commands.py
                        └─ Shortcuts help
                                  ▲
ui/editor_context_menu.py ────────┘ (mismos callbacks)
```

## Verificación

- Tests unitarios de las funciones puras sobre texto (duplicar, eliminar, mover, comentar, indentar).
- Test de que las teclas nuevas no colisionan con la tabla de T-094.
- Test de UI: clic derecho abre el menú con las entradas esperadas y ejecuta la acción; smoke bajo `DISPLAY=:0.0`.
