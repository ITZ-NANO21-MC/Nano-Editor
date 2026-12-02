# 🐛 Bugs y Errores Pendientes de Refactorización

**Última actualización:** 2026-12-02<br>
**Estado:** En Proceso de Resolución (v4.0.1)

---

## Bug 1: Crash X11 — `X_CreatePixmap` con valor `0x0`

**Severidad:** 🔴 Alta (causa crash del editor)  
**Componente:** UI / Renderizado  

### Error
```
X Error of failed request:  BadValue (integer parameter out of range for operation)
  Major opcode of failed request:  53 (X_CreatePixmap)
  Value in failed request:  0x0
  Serial number of failed request:  578922
  Current serial number in output stream:  578930
```

### Descripción
Un widget de `customtkinter` intenta crear un pixmap (buffer gráfico) con dimensiones **0×0 píxeles**, lo cual es inválido en X11. Esto causa un crash inmediato del editor.

### Causas Probables
1. **SVG no convertido a CTkImage** — El warning al inicio confirma esto:
   ```
   CTkButton Warning: Given image is not CTkImage but <class 'tksvg.SvgImage'>.
   Image can not be scaled on HighDPI displays, use CTkImage instead.
   ```
   Un ícono SVG sin dimensiones válidas podría generar un pixmap de tamaño 0.
2. **Panel colapsado a 0px** — Un panel que se renderiza antes de tener dimensiones asignadas.
3. **Widget sin tamaño en layout** — Algún componente que no tiene `width`/`height` explícito.

### Pasos para Reproducir
1. Ejecutar `./run.sh`
2. Usar el editor normalmente (el crash parece intermitente)
3. El crash ocurre cuando se intenta renderizar el widget problemático

### Solución Propuesta
- [ ] Buscar todos los usos de `tksvg.SvgImage` y convertirlos a `CTkImage`
- [ ] Agregar validación de dimensiones mínimas (>0) antes de crear pixmaps
- [x] **Confirmado:** El error se origina en `ui/sidebar.py:L78` al usar `icon_to_image` sin envoltorio `CTkImage`.

---

## Bug 2: Nano-Agent alucina contenido cuando el archivo no existe

**Severidad:** 🟡 Media  
**Componente:** AI / Agent (`ai/agent.py`)

### Descripción
Cuando el agente recibe una tarea sobre un archivo que no existe (ej: `api.py`), en lugar de reportar el error al usuario, genera código inventado (un juego de consola completo) como su "pensamiento" y reporta haber completado la tarea exitosamente.

### Log Relevante
```
INFO: Executing tool: fs_read_file with args: {'path': 'api.py'}
INFO: ❌ Error: File not found: .../api.py
INFO: 🔄 Agent Step 2/10
INFO: Executing tool: fs_list_dir with args: {'path': '.'}
INFO: 🔄 Agent Step 3/10
INFO: 🤖 Agent Thought: [~250 líneas de código inventado]
Final Answer: The api.py file has been refactored.
INFO: ✅ Agent finished (no more tools).
```

### Solución Propuesta
- [ ] Agregar validación en `ai/agent.py`: si el archivo objetivo no existe, abortar la tarea e informar al usuario
- [ ] Mejorar el system prompt (`ai/prompts.py`) para instruir al agente a no inventar archivos
- [ ] Implementar un mecanismo de verificación post-tarea que compare el estado antes/después

---

## Bug 3: Tool `terminal_run` se registra dos veces

**Severidad:** 🟢 Baja (no causa errores funcionales, solo es ineficiente)  
**Componente:** AI / Tools (`ai/tools.py`)

### Log
```
INFO: Tool registered: terminal_run
INFO: Tool registered: terminal_run
```

### Descripción
La herramienta `terminal_run` se registra dos veces durante la inicialización. El sistema ya maneja duplicados (reemplaza en lugar de duplicar), pero el doble registro es innecesario.

### Solución Propuesta
- [ ] Identificar dónde se llama `register_tool("terminal_run", ...)` por segunda vez
- [ ] Eliminar el registro duplicado
- [ ] **Nota:** Investigar si `AIAgent` y `AIAssistant` instancian `ToolRegistry` por separado.

---

## Bug 4: Grep Search Silencioso (UnicodeDecodeError)

**Severidad:** 🟡 Media  
**Componente:** AI / Tools (`ai/tools.py`)

### Descripción
El método `grep_search` captura excepciones de decodificación de forma silenciosa (`pass`). Esto hace que el agente crea que no hay resultados en archivos que tengan caracteres especiales o codificaciones mixtas, en lugar de intentar una lectura binaria o reportar el error de codificación.

### Solución Propuesta
- [ ] Implementar detección de codificación (chardet) o usar `errors='ignore'` en la apertura de archivos.
- [ ] Notificar al agente si un archivo fue omitido por errores de lectura.

---

## Bug 5: Desincronización de Directorio de Trabajo (CWD)

**Severidad:** 🟡 Media  
**Componente:** Terminal / Agent Tools

### Descripción
Cuando el usuario ejecuta comandos `cd` en la terminal integrada, el `workspace_root` de las herramientas de IA (File System Tools) no se actualiza automáticamente. Esto provoca que el agente intente leer o escribir archivos en rutas que ya no coinciden con la ubicación actual del usuario en la terminal.

### Solución Propuesta
- [ ] Sincronizar el estado del directorio entre el proceso de la terminal y el `ToolRegistry` a través del `EventBus`.

---

## Bug 6: Fallo de `replace_file_content` por Indentación Hallucinada

**Severidad:** 🟡 Media  
**Componente:** AI / Tools (`ai/tools.py`)

### Descripción
La herramienta de reemplazo exige una coincidencia exacta del bloque de texto. Si la IA alucina un solo espacio o tabulación diferente (muy común en bloques grandes), el reemplazo falla. El sistema actual de "normalización" es insuficiente para diferencias de indentación complejas.

### Solución Propuesta
- [ ] Implementar un sistema de reemplazo basado en "fuzzy matching" o por rangos de líneas.
- [ ] Mejorar el pre-procesamiento del `target_text` para ignorar variaciones de espacios en blanco al final de la línea.

---

## Bug 7: `TypeError` en los `bind` de Tkinter al construir el DebugPanel ✅ Resuelto

**Severidad:** 🟠 Media (inunda la stderr y rompe los eventos del panel)<br>
**Componente:** UI / Debugger (`ui/debug_panel.py`)<br>
**Introducido en:** `8a1be9f` (Fase 3, Parte 1)<br>
**Resuelto el:** 2026-12-02

### Error
```
Exception in Tkinter callback
Traceback (most recent call last):
  File "/usr/lib/python3.12/tkinter/__init__.py", line 1966, in __call__
    args = self.subst(*args)
TypeError: DebugPanel._substitute() takes 2 positional arguments but 20 were given
```

### Descripción
`DebugPanel` definía `_substitute(self, value)` para resolver `${file}` y
`${workspaceFolder}` en la configuración de lanzamiento. Ese nombre **sobrescribe**
`tkinter.Misc._substitute(self, *args)`, el conversor interno que Tkinter usa en
cada `bind()` (`tkinter/__init__.py:1398`).

CustomTkinter enlaza `<Configure>` sobre el propio widget en su constructor
(`ctk_base_class.py:71`), por lo que Tkinter invoca el método del panel con los
20 argumentos de sustitución del evento. El error aparece al arrancar y cada vez
que se redibuja el panel (p. ej., al limpiar breakpoints).

### Solución Aplicada
- [x] Renombrar `DebugPanel._substitute` a `_resolve_config_value` para no
      sombrear el método interno de Tkinter.
- [x] Actualizar las 3 llamadas (`program`, `args`, `cwd`) en
      `_get_selected_program`, `_selected_args` y `_selected_cwd`.
- [x] Añadir el test de regresión
      `test_raw_tk_bindings_are_not_broken_by_a_custom_substitute` en
      `tests/test_debug_panel_ui.py` (verificado en rojo antes del fix).

### Verificación
- `tests/test_debug_panel_ui.py`: 17 passed.
- Suite completa con `DISPLAY`: 215 passed.
- Smoke test de arranque de `App`: sin `Exception in Tkinter callback` en stderr.
