"""Smoke tests de la GUI que requieren un display X11.

Cubren la regresión del bug #1 (crash `X_CreatePixmap` con pixmaps 0x0) y
validan que la UI se construye sin errores X11.

Se saltan automáticamente si no hay `DISPLAY`. Para ejecutarlos:

    Xvfb :99 -screen 0 1280x900x24 &
    DISPLAY=:99 pytest tests/test_ui_smoke.py -q
"""

import os

import pytest

pytestmark = pytest.mark.skipif(
    not os.environ.get("DISPLAY"),
    reason="Requiere un display X11 (variable DISPLAY)",
)


@pytest.fixture(scope="module")
def app():
    from core.editor_view import App

    instance = App()
    yield instance
    try:
        instance.destroy()
    except Exception:
        pass


def test_app_starts_without_x_error(app):
    """La app arranca y redibuja sin abortar el servidor X."""
    app.update_idletasks()
    app.update()
    assert app.winfo_exists()
    assert app.winfo_width() > 0


def _icon_size(img):
    """Tamaño de un ``CTkImage``, ``PhotoImage`` o ``SvgImage``."""
    if hasattr(img, "cget") and img.cget("size") is not None:
        return img.cget("size")
    return img.width(), img.height()


def test_sidebar_icons_are_valid(app):
    """Los iconos de la sidebar se rasterizan con tamaño > 0 (bug #1)."""
    icons = getattr(app.sidebar, "icons", {})
    assert icons, "La sidebar no renderizó ningún icono"
    for name, img in icons.items():
        assert img is not None, f"icono '{name}' no renderizado"
        width, height = _icon_size(img)
        assert width > 0 and height > 0, f"icono '{name}' con tamaño 0x0"


def test_file_tree_icons_are_valid(app):
    """Los iconos del árbol tienen tamaño válido o se descartan (bug #1)."""
    tree_icons = getattr(app.file_tree, "tree_icons", {})
    assert tree_icons, "El árbol de archivos no renderizó ningún icono"
    for name, img in tree_icons.items():
        if img is None:
            continue  # icono descartado de forma segura
        width, height = _icon_size(img)
        assert width > 0 and height > 0, f"icono '{name}' con tamaño 0x0"


def test_file_tree_populates_items(app, tmp_path):
    """Poblar el árbol con iconos no debe lanzar errores de Tcl/X11."""
    (tmp_path / "modulo.py").write_text("print('hola')\n")
    (tmp_path / "carpeta").mkdir()

    tree = app.file_tree
    tree._populate_tree("", str(tmp_path))
    app.update_idletasks()

    children = tree.tree.get_children("")
    assert children, "el árbol no muestra ningún elemento"


def _labels(widget):
    found = []
    for child in widget.winfo_children():
        try:
            value = child.cget("text")
            if value:
                found.append(str(value))
        except Exception:
            pass
        found.extend(_labels(child))
    return found


def test_settings_entry_exists_in_view_menu(app):
    labels = []
    for button, items in app.menu_bar.menu_buttons.items():
        if button.cget("text") == "View":
            labels = [item[0] for item in items if item]
    assert any("Settings" in label for label in labels)


def test_extensions_panel_has_snippet_import_button(app):
    texts = _labels(app.extensions_panel)
    assert any("Importar snippets" in text for text in texts)
    assert callable(getattr(app, "import_vscode_snippets", None))


def test_extensions_header_buttons_stay_usable(app):
    app.show_extensions()
    app.update()
    header = app.extensions_panel.winfo_children()[0]
    found = {}
    for child in header.winfo_children():
        try:
            text = child.cget("text")
        except Exception:
            continue
        if text:
            found[str(text)] = child
    assert "Tema" in found and "Recargar" in found
    for label in ("Tema", "Recargar"):
        assert found[label].winfo_ismapped(), f"{label} no es visible"
        assert found[label].winfo_width() >= 20, f"{label} quedó demasiado estrecho"


def test_appearance_window_is_scrollable(app):
    import customtkinter as ctk
    from ui.sidebar import AppearanceSettingsWindow

    win = AppearanceSettingsWindow(app, app)
    win.update_idletasks()
    assert isinstance(win.content_frame, ctk.CTkScrollableFrame)
    assert win.font_family_menu.winfo_exists()
    win.destroy()


def test_settings_button_visible_in_small_window(app):
    app.geometry("800x500+50+50")
    app.update()
    btn = app.sidebar.buttons["settings"]
    assert btn.winfo_ismapped()
    assert btn.winfo_y() + btn.winfo_height() <= app.sidebar.winfo_height()
    app.geometry("1000x700+50+50")


def test_user_snippets_load_from_active_workspace(app, tmp_path):
    lib = tmp_path / ".nano" / "snippets"
    lib.mkdir(parents=True)
    (lib / "python.json").write_text(
        '{"language":"python","snippets":{"myfor":{"body":"for x in y:\\n    $0"}}}',
        encoding="utf-8",
    )
    app.workspace_manager.folders[:] = [str(tmp_path)]
    app._reload_snippet_libraries()
    assert app.tab_manager.text_area.snippet_manager.get("myfor", "python") is not None
