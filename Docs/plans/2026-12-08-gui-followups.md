# GUI follow-ups Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Hacer visible el engranaje Settings en ventanas bajas, dar scroll a Apariencia, mostrar modelos/proveedores de OpenCode y evitar que el catálogo 📚 congele la GUI.

**Architecture:** Ajustes en la barra de actividad y en `SettingsWindowBase`; helper `ai/opencode_models.py` que consulta `opencode models` con caché y se consume desde el hilo UI vía `after()`; carga del catálogo en un `Thread` daemon con la misma técnica.

**Tech Stack:** Python 3.11+, tkinter/customtkinter, pytest, CLI `opencode`.

**Spec:** `Docs/specs/2026-12-08-gui-followups-design.md`

## Global Constraints

- Comandos de test con `/home/nano/Documentos/dev-env/bin/python3`; tests de UI requieren `DISPLAY=:0.0` y ya llevan `skipif`.
- No modificar artefactos locales en `.nano/` del usuario.
- Conventional Commits.
- La selección de modelo de OpenCode se persiste en `.env`, aunque el backend ACP hoy no la envía en `session/new`/`session/prompt` (limitación documentada).

## Review Focus

- Ventana 800×500: el botón Settings debe seguir mapeado y dentro de la barra — test Task 1.
- Ventana de Apariencia pequeña: el combo de fuente debe ser alcanzable con scroll — test Task 2.
- `opencode models` falla o no está instalado: la GUI no debe romperse y debe avisar — test Task 3.
- Catálogo con miles de entradas: la ventana debe abrirse sin bloquear y mostrar progreso — test Task 4.
- Proveedores del catálogo OpenCode con caracteres raros: no deben romper el desplegable — test Task 3.

---

### Task 1: Engranaje Settings visible en ventanas bajas

**Files:** `ui/sidebar.py`, `tests/test_ui_smoke.py`

- [ ] **Step 1: Write the failing test**

```python
def test_settings_button_visible_in_small_window(app):
    app.geometry("800x500+50+50")
    app.update()
    btn = app.sidebar.buttons["settings"]
    assert btn.winfo_ismapped()
    assert btn.winfo_y() + btn.winfo_height() <= app.sidebar.winfo_height()
    app.geometry("1000x700+50+50")
```

- [ ] **Step 2: Run to verify it fails** — `env DISPLAY=:0.0 ... pytest tests/test_ui_smoke.py::test_settings_button_visible_in_small_window -q`. Expected: FAIL (`winfo_ismapped()` es 0).

- [ ] **Step 3: Implement** — en `VSCodeSidebar`, reducir `height` de los botones de actividad a 40 (superiores) y 36 (inferiores); mantener `width=48` e iconos de 20 px.

- [ ] **Step 4: Run to verify it passes** — mismo comando; Expected: PASS.

- [ ] **Step 5: Commit** — `git commit -m "fix(ui): keep Settings button visible in short windows"`

### Task 2: Scroll en Configuración de Apariencia

**Files:** `ui/sidebar.py`, `tests/test_ui_smoke.py`

- [ ] **Step 1: Write the failing test**

```python
def test_appearance_window_is_scrollable(app):
    import customtkinter as ctk
    from ui.sidebar import AppearanceSettingsWindow
    win = AppearanceSettingsWindow(app, app)
    win.update_idletasks()
    assert isinstance(win.content_frame, ctk.CTkScrollableFrame)
    assert win.font_family_menu.winfo_exists()
    win.destroy()
```

- [ ] **Step 2: Run to verify it fails** — Expected: FAIL (`content_frame` es `CTkFrame`).

- [ ] **Step 3: Implement** — `SettingsWindowBase.__init__(..., scrollable=False)` crea `CTkScrollableFrame` cuando `scrollable=True`; `AppearanceSettingsWindow` pasa `scrollable=True` y usa `self.content_frame` como contenedor de todos sus widgets (sin cambios en las otras ventanas).

- [ ] **Step 4: Run to verify it passes** — Expected: PASS.

- [ ] **Step 5: Commit** — `git commit -m "fix(ui): make appearance settings scrollable"`

### Task 3: Modelos y proveedores de OpenCode

**Files:** `ai/opencode_models.py` (nuevo), `ui/sidebar.py`, `tests/test_opencode_models.py` (nuevo)

**Interfaces:** `list_models() -> dict[str, list[str]]`, `clear_cache() -> None`.

- [ ] **Step 1: Write the failing tests**

```python
def test_list_models_parses_provider_prefixes(monkeypatch):
    import ai.opencode_models as m
    m.clear_cache()
    monkeypatch.setattr(m.subprocess, "run", lambda *a, **k: SimpleNamespace(
        returncode=0, stdout="google/gemini-2.5-flash\nopenai/gpt-4o\n"))
    models = m.list_models()
    assert models["google"] == ["gemini-2.5-flash"]
    assert models["openai"] == ["gpt-4o"]


def test_list_models_returns_empty_on_failure(monkeypatch):
    import ai.opencode_models as m
    m.clear_cache()
    def boom(*a, **k):
        raise FileNotFoundError()
    monkeypatch.setattr(m.subprocess, "run", boom)
    assert m.list_models() == {}
```

- [ ] **Step 2: Run to verify they fail** — Expected: FAIL (`No module named ai.opencode_models`).

- [ ] **Step 3: Implement helper** — `subprocess.run(["opencode", "models"], capture_output=True, text=True, timeout=10)`; parsear líneas con `/`, agrupar por proveedor; caché en memoria con TTL de 60 s; devolver `{}` ante `FileNotFoundError`, `TimeoutExpired` o `returncode != 0`.

- [ ] **Step 4: Implement GUI** — en `AIModelSettingsWindow`, si `backend_var.get() == "opencode"`: cargar `list_models()` en `threading.Thread(daemon=True)` y actualizar con `after(0, ...)`; desplegable de proveedores = claves del catálogo, modelos = lista del proveedor; ocultar/desactivar la sección de API key con el texto «OpenCode usa su propia autenticación». Conservar el comportamiento actual para `litellm`.

- [ ] **Step 5: Run to verify they pass** — `pytest tests/test_opencode_models.py -q` y `DISPLAY=:0.0 ... pytest tests/test_ui_smoke.py -q`.

- [ ] **Step 6: Commit** — `git commit -m "feat(ui): list OpenCode models and providers in AI settings"`

### Task 4: Catálogo OpenCode sin bloqueo

**Files:** `ui/opencode_catalog_window.py`, `tests/test_opencode_catalog_ui.py` (nuevo)

- [ ] **Step 1: Write the failing test**

```python
def test_catalog_refresh_does_not_block(catalog_root, monkeypatch):
    from ai.opencode_catalog import OpenCodeCatalog
    import time
    def slow(self):
        time.sleep(0.6)
        self.items = []
    monkeypatch.setattr(OpenCodeCatalog, "refresh", slow)
    win = OpenCodeCatalogWindow(ctk_root, catalog_root)
    start = time.perf_counter()
    win.refresh()
    assert time.perf_counter() - start < 0.2
    assert "Cargando" in win.status.cget("text")
```

El fixture `ctk_root` crea un `ctk.CTk()` con `DISPLAY`; `catalog_root` es `tmp_path` vacío.

- [ ] **Step 2: Run to verify it fails** — Expected: FAIL (refresh bloquea ~0.6 s).

- [ ] **Step 3: Implement** — `refresh()` muestra «Cargando catálogo…», desactiva los botones y lanza `Thread(daemon=True)` que llama a `self.catalog.refresh()` y hace `self.after(0, self._populate)`. Mover a `_populate()` el borrado/llenado del `Treeview` y el estado final. Evitar reentradas con `self._loading`.

- [ ] **Step 4: Run to verify it passes** — Expected: PASS; verificar además que tras ~1 s el tree queda poblado o vacío según corresponda.

- [ ] **Step 5: Commit** — `git commit -m "perf(ui): load OpenCode catalog off the UI thread"`

### Task 5: Documentación y cierre

**Files:** `README.md`, `.context/STATE.md`, `Docs/specs/2026-12-08-gui-followups-design.md`, `Docs/plans/2026-12-08-gui-followups.md`

- [ ] **Step 1:** documentar los cuatro cambios y la limitación del modelo ACP en README/STATE.
- [ ] **Step 2:** suite completa con `DISPLAY=:0.0`; reportar los fallos preexistentes conocidos (`test_large_file_lexing_budget`, flakiness de `test_ui_smoke.py`) y verificar los tests nuevos aislados.
- [ ] **Step 3:** commit `docs(ui): document follow-up UX fixes` y push a `main`.
