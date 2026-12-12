# Completion Providers Implementation Plan

> **Para el ejecutor:** TDD por tarea (test que falla → fix mínimo → verificación → commit).
> Diseño: `Docs/specs/2026-12-12-completion-providers-design.md`.

**Goal:** Evitar `claclass` y ofrecer autocompletado por lenguaje con capas: JSON estático, Jedi y LSP opcional.

**Architecture:** `_replace_current_prefix()` centraliza la inserción; `CompletionProvider` agrega fuentes; `LspClient` habla JSON-RPC con servidores opcionales.

**Tech Stack:** Python stdlib, Jedi, JSON, subprocess, pytest.

## Global Constraints

- Los proveedores son aditivos; Jedi sigue siendo la fuente semántica de Python.
- LSP es opcional y no se arranca salvo activación explícita.
- Los cambios de prefijo no deben alterar其他 texto de la línea.

## Review Focus

- `cla` + `class` → `class` también con ghost text y IA.
- Un lenguaje sin Jedi devuelve al menos keywords del JSON.
- Servidor LSP caído no rompe el editor.

---

### T-099: Reemplazo de prefijo

**Files:** `core/text_area.py`, `core/completion_popup.py`, `ui/ai_completion_popup.py`, `tests/test_completion_replace.py`

- [ ] **Step 1:** test con `cla` y sugerencia `class` en los 4 caminos; Expected: FAIL (`claclass`).
- [ ] **Step 2:** implementar `_replace_current_prefix()` y usarla en todos los callbacks.
- [ ] **Step 3:** verificar tests y UI smoke.
- [ ] **Step 4:** commit `fix(completion): replace typed prefix instead of appending`.

### T-100: Proveedor estático de keywords

**Files:** `completion_providers/keywords.json`, `core/completion_provider.py`, `core/text_area.py`, `tests/test_static_completion.py`

- [ ] **Step 1:** test con archivo `.js`: `funct` sugiere `function`; Expected: FAIL.
- [ ] **Step 2:** cargar JSON por extensión, combinar con Jedi/snippets en el popup.
- [ ] **Step 3:** verificar tests.
- [ ] **Step 4:** commit `feat(completion): add static keyword provider per language`.

### T-101: Adaptador LSP opcional

**Files:** `core/lsp_client.py`, `ui/sidebar.py` (activación), `core/editor_view.py`, `tests/test_lsp_client.py`

- [ ] **Step 1:** test con servidor falso: initialize → completion → shutdown; Expected: FAIL.
- [ ] **Step 2:** implementar `LspClient` JSON-RPC por stdio, registry por extensión y activación en Settings.
- [ ] **Step 3:** verificar tests; comprobar que servidor caído no rompe el editor.
- [ ] **Step 4:** commit `feat(lsp): add optional language server adapter`.
