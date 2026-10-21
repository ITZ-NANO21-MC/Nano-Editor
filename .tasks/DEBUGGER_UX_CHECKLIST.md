# Checklist de UX — Panel de Debugger (T-H003)

> Revisión por consola + validación automatizada bajo Xvfb.
> Cobertura funcional: `tests/test_debug_panel_ui.py` (7 tests) y `tests/test_ui_smoke.py` (4 tests).
> Ejecución: `Xvfb :99 -screen 0 1280x900x24 & DISPLAY=:99 pytest tests/test_debug_panel_ui.py tests/test_ui_smoke.py -q`

## 1. Configuración de depuración (`launch.json`)

- [x] Carga `.nano/launch.json` del workspace activo al abrir el panel.
- [x] El selector (`CTkOptionMenu`) lista las configuraciones por nombre.
- [x] Si no hay `launch.json`, muestra "No configurations" sin fallar.
- [x] Recarga automática al cambiar el workspace (evento `WORKSPACE_CHANGED`).
- [ ] *Pendiente (humano):* botón explícito "Recargar configuraciones" para cambios manuales en disco.

## 2. Controles de ejecución

- [x] "Run Current File" y "Debug Current File".
- [x] Continue / Over / Into / Stop se habilitan sólo durante la sesión.
- [x] Stop limpia variables, call stack y el resaltado de línea.
- [ ] *Pendiente (humano):* el botón "Run" ignora la configuración seleccionada (sólo "Debug" la usa).

## 3. Breakpoints

- [x] Lista agrupada por archivo con `archivo:línea` y botón de eliminar.
- [x] "Clear All" vacía la lista y redibuja los números de línea.
- [x] Sincronización con los números de línea del editor (`connect_line_numbers`).
- [ ] *Pendiente (humano):* se muestra sólo el basename; con dos archivos homónimos no se distinguen.

## 4. Variables

- [x] Parseo de `locals()` / `globals()` de pdb (`VariableInspector`).
- [x] Vista con nombre, valor y tipo; scroll cuando hay muchas variables.
- [x] Estado vacío claro ("Not debugging.").
- [ ] *Pendiente (humano):* no hay selector de scope (locals/globals) ni de watchdog de expresiones.
- [ ] *Pendiente (humano):* los valores largos no se pueden desplegar en un popup.

## 5. Call stack

- [x] Parseo del comando `w` de pdb y también del formato de traceback estándar.
- [x] El frame actual se marca con "▶" y color distinto.
- [x] Clic en un frame navega a `archivo:línea` (`open_file_at_line`).
- [ ] *Pendiente (humano):* no se muestran los argumentos de cada frame.

## 6. Consola de depuración

- [x] Recibe la salida de pdb (`append_output`).
- [x] Estado de solo lectura, con auto-scroll al final.
- [ ] *Pendiente (humano):* no permite escribir comandos de pdb manualmente.

## 7. Resaltado de la línea actual

- [x] La línea en pausa se resalta en el editor con el tag `debug_current`.
- [x] El resaltado se limpia al parar la sesión o limpiar la inspección.
- [x] Se hace scroll automático a la línea en pausa.

## 8. Estabilidad visual (bug #1)

- [x] Los iconos SVG que se rasterizan a 0×0 se descartan (`core/icon_utils.render_icon`).
- [x] Smoke test: la app arranca, redibuja y puebla el árbol bajo X11 virtual sin errores de Tcl.
- [ ] *Pendiente (humano):* `CTkButton` avisa de que `tksvg.SvgImage` no es `CTkImage`; en pantallas HiDPI los iconos no se escalan. Requiere convertir a `CTkImage` (PIL) o aceptar el aviso.

## Observaciones de la consola (sin display real)

1. El aviso de CustomTkinter sobre `SvgImage` aparece en cada creación de botón con icono.
2. Con el panel oculto (`pack`/`grid` pendientes) los widgets se crean igualmente: coste de arranque menor, sin errores.
3. `DebugPanel` se suscribe a `WORKSPACE_CHANGED`; se desuscribe al destruirse el panel (corregido en esta revisión).
