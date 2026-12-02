# Manual de Usuario: Sistema de Plugins (v4.0)

El sistema de plugins permite añadir funciones a NanoEditor mediante ficheros Python por workspace.

## 🏗️ Arquitectura

- `plugins/plugin_api.py`: API pública (`Plugin`, `PluginMetadata`, `PluginContext`).
- `plugins/plugin_manager.py`: descubrimiento, orden por dependencias, activación/desactivación y hot-reload.
- `ui/extensions_panel.py`: panel **Extensions** con lista, detalles y recarga.
- `plugins/theme_importer.py`: importación de colores de temas `.json` de VSCode.
- `event_bus.py`: eventos de ciclo de vida (`plugin_loaded`, `plugin_enabled`, `plugin_disabled`, `plugin_reloaded`, `plugins_reloaded`, ...).

## 📦 Instalación

No hay marketplace todavía. Para "instalar" un plugin:

1. Crea el directorio `.nano/plugins/` en el workspace abierto.
2. Copia ahí un fichero `.py` que defina una clase que herede de `Plugin`.
3. El editor lo detecta automáticamente, o pulsa **Recargar** en el panel **Extensions**.

El estado activo/inactivo se guarda en `.nano/plugins.json`. Cada workspace tiene su propio directorio y estado. El manager se crea al arrancar con el primer workspace; si cambias de workspace, reinicia el editor.

## 🧩 API mínima

```python
from plugins.plugin_api import Plugin, PluginMetadata

class HolaPlugin(Plugin):
    metadata = PluginMetadata(
        name="hola",
        version="1.0.0",
        description="Saluda desde el editor",
        dependencies=(),
        provides=(),
    )

    def activate(self):
        self.context.event_bus.emit("plugin_saludo", "hola")

    def deactivate(self):
        pass

    def commands(self):
        return {"hola.saludar": lambda: print("¡Hola!")}

    def hooks(self):
        return {}

    def providers(self):
        return {}
```

- `activate()` se llama al cargar si el plugin está habilitado (por defecto lo está).
- `commands()` aporta entradas al menú **Plugins**.
- `dependencies` garantiza el orden de activación; `provides` registra servicios y detecta conflictos de proveedor.
- `hooks()` y `providers()` son registros consultables vía `app.plugin_manager`; hoy la app **no los dispara automáticamente**. Para reaccionar a eventos usa `self.context.event_bus.subscribe(...)`.

## 🔄 Gestión en la UI

- Panel **Extensions**: **Activar/Desactivar**, **Detalles** y **Recargar**.
- Menú **Plugins**: comandos de los plugins activos (se actualiza con los eventos del bus).
- Botón **Tema**: importa un tema de VSCode (ver más abajo).
- El polling revisa cambios de `mtime`/`size` cada 2 s y recarga los plugins afectados.

## 🎨 Importar un tema de VSCode

1. En **Extensions**, pulsa **Tema**.
2. Selecciona un archivo `.json` de tema de VSCode.
3. Se leen estas claves de `colors`:
   - `editor.background` → fondo del editor
   - `editor.foreground` → texto del editor
   - `editorCursor.foreground` → cursor
   - `sideBar.background` → se lee (aún no se aplica)
   - `statusBar.background` → barra de estado
4. Solo se aceptan colores hexadecimales que empiecen por `#`.
5. Se aplican en caliente; **no se guardan** al reiniciar y no incluyen token colors de sintaxis.

## ⚠️ Limitaciones

- No hay sandbox todavía: un plugin es código Python con acceso al proceso y al workspace. Carga solo plugins de confianza; T-018 implementará acceso de sólo lectura, sin `subprocess` ni red.
- No habrá marketplace remoto (T-019 descartada): la instalación es local por carpeta.
- El tema importado no persiste y `sideBar.background` aún no se aplica.
- Los `hooks`/`providers` no tienen disparo automático desde la aplicación.
