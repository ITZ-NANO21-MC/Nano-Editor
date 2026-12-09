# Diseño corto: cuatro mejoras de UI/UX (seguimiento)

**Fecha:** 2026-12-08
**Estado:** propuesto para el plan de seguimiento aprobado por el usuario.

## Intención y hallazgos

1. **Engranaje Settings oculto:** reproducido con ventana 800×500. La barra tiene 8 botones superiores de 48 px + 2 inferiores de 48 px = 480 px, más que la altura disponible; `pack(side="bottom")` expulsa los inferiores. Causa: altura insuficiente, no el icono.
2. **Apariencia sin scroll:** `SettingsWindowBase` usa geometría fija 400×450 y un `CTkFrame`; el combo de fuente queda fuera del área visible.
3. **OpenCode sin modelos:** `AIModelSettingsWindow` solo conoce los proveedores hardcoded de LiteLLM; `OpenCodeBackend` no lista modelos. `opencode models` existe y devuelve líneas `proveedor/modelo`.
4. **Catálogo 📚 se cuelga:** `OpenCodeCatalogWindow.refresh()` escanea `~/.config/opencode` de forma síncrona en el hilo UI.

## Decisiones (enfoques)

| Tema | Decisión | Por qué |
|---|---|---|
| Engranaje | Reducir altura de botones de actividad (40 px arriba, 36 px abajo) y verificar con ventana 800×500 | Mantiene el icono sin imponer un tamaño mínimo de ventana; `View → Settings...` ya existe como respaldo |
| Apariencia | Hacer el `content_frame` de la base opcionalmente `CTkScrollableFrame`; Apariencia lo activa | No cambia las otras ventanas de settings |
| OpenCode | Helper `ai/opencode_models.py` con `opencode models` (subprocess, timeout, caché) y carga en hilo; poblar proveedores/modelos del desplegable | No hay API ACP para modelos; el CLI sí los expone y evita bloquear la UI |
| Catálogo | Cargar en `Thread` daemon, mostrar "Cargando…", poblar con `after(0, …)`, desactivar botones durante la carga | Soluciona el bloqueo sin quitar información |

## No objetivos

- No cambiar la semántica del backend ACP: hoy `session/new`/`session/prompt` no envían el modelo, así que la selección se guarda en `.env` pero OpenCode puede seguir usando su modelo por defecto. Queda como limitación documentada y tema futuro.
- No rediseñar la barra de actividad ni añadir marketplace.
- No tocar los artefactos locales de `.nano/` del usuario.

## Archivos a tocar

`ui/sidebar.py`, `ui/opencode_catalog_window.py`, `ai/opencode_models.py` (nuevo), `tests/test_ui_smoke.py`, `tests/test_opencode_models.py` (nuevo), `tests/test_opencode_catalog_ui.py` (nuevo), `README.md`.
