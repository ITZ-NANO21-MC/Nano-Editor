# i18n and Response Language Implementation Plan

> **Para el ejecutor:** tarea por tarea con TDD (test que falla → fix mínimo → verificación → commit).
> Diseño: `Docs/specs/2026-12-12-i18n-response-language-design.md`.

**Goal:** Permitir GUI en español o inglés y garantizar que las respuestas de la IA salgan en español por defecto sin traducir los prompts internos.

**Architecture:** Catálogos JSON + `t(key)` con evento `LANGUAGE_CHANGED`; directiva de idioma añadida por `ai/prompts.py` a todos los prompts de agente/asistencia/backends.

**Tech Stack:** Python stdlib (`json`), customtkinter, `event_bus`, pytest.

## Global Constraints

- Identificadores y claves en inglés; textos de usuario desde catálogos.
- Fallback a inglés si falta una clave o el idioma es inválido.
- Los prompts internos siguen en inglés; solo cambia la directiva de salida.
- No traducir código, rutas ni identificadores.

## Review Focus

- Claves duplicadas o faltantes entre `es.json` y `en.json`.
- Cambio de idioma sin reiniciar: menús reconstruidos y paneles actualizados.
- Respuesta en español en Explain/Fix/Docstring, agente y panel OpenCode.
- Directiva duplicada si se llama dos veces al constructor de prompts.

---

### T-087: Infraestructura i18n

**Files:** `i18n.py`, `locales/es.json`, `locales/en.json`, `config.py`, `.env.example`, `event_bus.py`, `tests/test_i18n.py`

- [ ] **Step 1:** test de claves equivalentes, `t()` con idioma válido/inválido y emisión de `LANGUAGE_CHANGED` al cambiar. Expected: FAIL.
- [ ] **Step 2:** implementar `t(key, **kwargs)`, `set_language(lang)`, `current_language()`, carga de JSON con fallback.
- [ ] **Step 3:** verificar tests en verde.
- [ ] **Step 4:** commit `feat(i18n): add language catalogs and locale switch`.

### T-088: Textos de la GUI

**Files:** `ui/menu_bar.py`, `ui/sidebar.py`, `ui/test_explorer.py`, `ui/extensions_panel.py`, `ui/methodology_window.py`, `ui/ai_session_panel.py`, `ui/about_window.py`, `ui/shortcuts_window.py`, `locales/*.json`, `tests/test_i18n_ui.py`

- [ ] **Step 1:** test que construye el menú en `es` y `en` y compara etiquetas; Expected: FAIL.
- [ ] **Step 2:** sustituir literales por `t(...)`; suscribir menús/paneles a `LANGUAGE_CHANGED`.
- [ ] **Step 3:** verificar test y UI smoke.
- [ ] **Step 4:** commit `feat(ui): translate menus and panels using i18n catalogs`.

### T-089: Idioma de respuesta de la IA

**Files:** `ai/prompts.py`, `ai/assistant.py`, `ai/agent.py`, `ai/snippet_generator.py`, `ai/completion.py`, `ai/opencode_cli_backend.py`, `ai/opencode_sdk_backend.py`, `tests/test_response_language.py`

- [ ] **Step 1:** test que construye prompts con `RESPONSE_LANGUAGE=es` y comprueba la directiva exacta una sola vez; con `en`, sin directiva. Expected: FAIL.
- [ ] **Step 2:** implementar `response_language_directive()` en `ai/prompts.py` y concatenarla en los system prompts y en el prompt inicial de los backends OpenCode.
- [ ] **Step 3:** verificar tests.
- [ ] **Step 4:** commit `feat(ai): force Spanish responses via shared prompt directive`.

### T-090: Documentación y paneles de ayuda

**Files:** `README.md`, `.context/PATTERNS.md`, `.context/STATE.md`, `.tasks/TASKS.md`, `ui/about_window.py`, `ui/shortcuts_window.py`, `locales/*.json`

- [ ] **Step 1:** actualizar About/Shortcuts con las funciones y atajos reales (incluidos los cambios de ADR-006) y la versión v4.0.
- [ ] **Step 2:** documentar `LANGUAGE` / `RESPONSE_LANGUAGE` y la regla de catálogos.
- [ ] **Step 3:** verificar suite completa (reportar fallos preexistentes conocidos).
- [ ] **Step 4:** commit `docs(i18n): document language settings and refresh help panels`.
