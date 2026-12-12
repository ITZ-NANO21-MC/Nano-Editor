# Diseño: internacionalización de la GUI e idioma de respuesta de la IA

**Fecha:** 2026-12-12
**Estado:** propuesto
**Alcance:** GUI bilingüe (es/en) y respuestas de IA siempre en español por defecto.

## Intención

Hoy los textos están mezclados: menús en inglés (`ui/menu_bar.py`), paneles en español y prompts 100 % en inglés (`ai/prompts.py`). El usuario quiere poder elegir idioma de interfaz y que las respuestas de los modelos sean en español sin traducir los prompts internos (para no perder calidad).

## Objetivos

1. Selector de idioma de GUI (`LANGUAGE=es|en`) con catálogos `es.json`/`en.json`.
2. Directiva de idioma de respuesta (`RESPONSE_LANGUAGE=es`) inyectada en todos los prompts.
3. Cambio de idioma en caliente vía `LANGUAGE_CHANGED`.
4. Cobertura de tests de claves y de round-trip de idioma.

## No objetivos

- Traducir los prompts internos del agente (se mantienen en inglés).
- Traducir código, identificadores, rutas ni nombres propios.
- Reescribir respuestas enteras por post-proceso (rompería código/formato).

## Enfoques considerados

| Enfoque | Decisión | Motivo |
|---|---|---|
| `gettext` (.po/.mo) | Descartado | Requiere compilación y herramientas externas; excesivo para el tamaño del proyecto |
| Catálogos JSON + `t(key)` | **Elegido** | Simple, testeable, sin dependencias; fallback a inglés |
| Prompts traducidos | Descartado | Degrada calidad y dobla mantenimiento |
| Directiva de respuesta en system prompt | **Elegido** | Una sola línea cubre agente, asistencia, CLI, SDK y ACP |

## Arquitectura

```
.env / config
  LANGUAGE=es
  RESPONSE_LANGUAGE=es
        │
        ▼
   i18n.py ── carga locales/es.json | locales/en.json
        │        t("menu.new_tab") → "Nueva pestaña" / "New Tab"
        │
        ├─ UI: menús, paneles, diálogos, About/Shortcuts
        │
        └─ Prompts: ai/prompts.py añade directiva de respuesta
                    (agente, Explain/Fix/Docstring/Translate/Optimize,
                     autocompletado, snippets, OpenCode CLI/SDK/ACP)

event_bus: LANGUAGE_CHANGED → reconstruir menús y actualizar etiquetas
```

## Formato de catálogo

```json
{
  "menu": {
    "file": "Archivo",
    "new_tab": "Nueva pestaña"
  },
  "test_explorer": {
    "refresh": "Refrescar"
  }
}
```

Claves anidadas por módulo; `t("menu.new_tab", fallback="New Tab")`. Si falta la clave en el idioma activo, se usa `en.json` y se registra un warning.

## Directiva de respuesta

Texto común añadido al final del system prompt:

> *Responde siempre en español, incluyendo el razonamiento visible y las explicaciones. Conserva en inglés solo código, identificadores, rutas y nombres propios.*

Si `RESPONSE_LANGUAGE=en`, la directiva se omite (los prompts ya están en inglés).

## Archivos a tocar

- `i18n.py`, `locales/es.json`, `locales/en.json` (nuevos).
- `config.py` / `.env.example`: `LANGUAGE`, `RESPONSE_LANGUAGE`.
- `event_bus.py`: `LANGUAGE_CHANGED`.
- `ui/menu_bar.py`, `ui/sidebar.py`, `ui/test_explorer.py`, `ui/extensions_panel.py`, `ui/methodology_window.py`, `ui/ai_session_panel.py`, `ui/about_window.py`, `ui/shortcuts_window.py`.
- `ai/prompts.py`, `ai/assistant.py`, `ai/agent.py`, `ai/snippet_generator.py`, `ai/completion.py`, `ai/opencode_cli_backend.py`, `ai/opencode_sdk_backend.py`.
- `tests/test_i18n.py`, `tests/test_response_language.py`, `README.md`, `.context/PATTERNS.md`.

## Verificación

- Mismo conjunto de claves en `es.json` y `en.json`.
- `t()` con idioma inválido cae a inglés.
- Cambiar `LANGUAGE` emite el evento y actualiza un menú y un panel.
- Los prompts construidos contienen la directiva si `RESPONSE_LANGUAGE=es`.
