"""Tests TDD para T-096: reconfiguración de pesos del grid al ocultar/mostrar paneles."""
import os
import time
from types import SimpleNamespace

import pytest


class _FakeContent:
    """Stub ligero del contenedor grid principal de App."""

    def __init__(self):
        self.rows: dict[int, dict[str, int]] = {
            0: {"weight": 70, "minsize": 0},
            1: {"weight": 15, "minsize": 0},
            2: {"weight": 15, "minsize": 0},
        }
        self.cols: dict[int, dict[str, int]] = {
            0: {"weight": 0, "minsize": 48},
            1: {"weight": 0, "minsize": 250},
            2: {"weight": 1, "minsize": 0},
        }

    def grid_rowconfigure(self, index, **kwargs):
        cfg = self.rows.setdefault(index, {"weight": 0, "minsize": 0})
        if not kwargs:
            return dict(cfg)
        cfg.update(kwargs)
        return None

    def grid_columnconfigure(self, index, **kwargs):
        cfg = self.cols.setdefault(index, {"weight": 0, "minsize": 0})
        if not kwargs:
            return dict(cfg)
        cfg.update(kwargs)
        return None


class _FakeWidget:
    """Stub mínimo de widget administrado por grid."""

    def __init__(self, row: int, column: int, visible: bool = True, viewable: bool | None = None):
        self._info = {"row": row, "column": column}
        self._visible = visible
        self._viewable = viewable

    def grid(self, **_kwargs):
        self._visible = True

    def grid_remove(self):
        self._visible = False

    def grid_info(self):
        return dict(self._info) if self._visible else {}

    def winfo_viewable(self):
        if self._viewable is not None:
            return self._viewable
        return self._visible


def _make_fake_app(
    panel_visible: bool = True,
    terminal_visible: bool = True,
    gemini_visible: bool = True,
    viewable_override: bool | None = None,
):
    from core.editor_view import App

    app = App.__new__(App)
    app.content = _FakeContent()
    app.file_tree_visible = panel_visible
    app.panel_container = _FakeWidget(0, 1, visible=panel_visible, viewable=viewable_override)
    app.terminal_panel = _FakeWidget(1, 2, visible=terminal_visible, viewable=viewable_override)
    app.terminal = app.terminal_panel
    app.gemini_panel = _FakeWidget(2, 2, visible=gemini_visible, viewable=viewable_override)

    # Paneles laterales para probar todos los show_*
    for name in (
        "explorer_panel",
        "search_panel",
        "source_panel",
        "run_panel",
        "ai_panel",
        "extensions_panel",
        "settings_panel",
        "agent_panel",
        "test_explorer",
    ):
        setattr(app, name, _FakeWidget(0, 0, visible=(name == "explorer_panel")))
    app.current_panel = app.explorer_panel
    return app


def _row_weights(content) -> tuple[int, int, int]:
    return (
        content.grid_rowconfigure(0)["weight"],
        content.grid_rowconfigure(1)["weight"],
        content.grid_rowconfigure(2)["weight"],
    )


def test_toggle_terminal_redistributes_row_weights():
    app = _make_fake_app()

    app.toggle_terminal()
    assert not app.terminal.grid_info()
    assert _row_weights(app.content) == (85, 0, 15)
    assert app.content.grid_columnconfigure(1)["minsize"] == 250

    app.toggle_terminal()
    assert app.terminal.grid_info()
    assert _row_weights(app.content) == (70, 15, 15)


def test_toggle_gemini_redistributes_row_weights():
    app = _make_fake_app()

    app.toggle_gemini()
    assert not app.gemini_panel.grid_info()
    assert _row_weights(app.content) == (85, 15, 0)

    app.toggle_gemini()
    assert app.gemini_panel.grid_info()
    assert _row_weights(app.content) == (70, 15, 15)


def test_hide_both_bottom_panels_gives_full_weight_to_editor():
    app = _make_fake_app()

    app.toggle_terminal()
    app.toggle_gemini()
    assert _row_weights(app.content) == (100, 0, 0)

    app.toggle_terminal()
    assert _row_weights(app.content) == (85, 15, 0)

    app.toggle_gemini()
    assert _row_weights(app.content) == (70, 15, 15)


def test_toggle_file_tree_collapses_and_restores_column_minsize():
    app = _make_fake_app()
    app.toggle_terminal()
    assert _row_weights(app.content) == (85, 0, 15)

    app.toggle_file_tree()
    assert not app.file_tree_visible
    assert not app.panel_container.grid_info()
    assert app.content.grid_columnconfigure(0)["minsize"] == 48
    assert app.content.grid_columnconfigure(1)["minsize"] == 0
    assert app.content.grid_columnconfigure(2)["weight"] == 1
    assert _row_weights(app.content) == (85, 0, 15)

    app.toggle_file_tree()
    assert app.file_tree_visible
    assert app.panel_container.grid_info()
    assert app.content.grid_columnconfigure(1)["minsize"] == 250
    assert _row_weights(app.content) == (85, 0, 15)


def test_toggle_uses_grid_info_even_when_unmapped():
    """Antes del mapeo Tk, winfo_viewable() es False aunque el widget esté en grid."""
    app = _make_fake_app(viewable_override=False)

    app.toggle_terminal()
    assert not app.terminal.grid_info()
    assert _row_weights(app.content) == (85, 0, 15)

    app.toggle_gemini()
    assert not app.gemini_panel.grid_info()
    assert _row_weights(app.content) == (100, 0, 0)


@pytest.mark.parametrize(
    "method_name,panel_attr",
    [
        ("show_explorer", "explorer_panel"),
        ("show_search", "search_panel"),
        ("show_source_control", "source_panel"),
        ("show_run_debug", "run_panel"),
        ("show_ai_assistant", "ai_panel"),
        ("show_extensions", "extensions_panel"),
        ("show_tests", "test_explorer"),
        ("show_settings", "settings_panel"),
        ("show_agent", "agent_panel"),
    ],
)
def test_show_panel_methods_restore_sidebar_column_and_preserve_row_weights(
    method_name, panel_attr
):
    app = _make_fake_app(panel_visible=False, terminal_visible=False, gemini_visible=True)
    app._refresh_layout_weights()
    assert app.content.grid_columnconfigure(1)["minsize"] == 0
    assert _row_weights(app.content) == (85, 0, 15)

    getattr(app, method_name)()

    assert app.file_tree_visible is True
    assert app.panel_container.grid_info()
    assert app.current_panel is getattr(app, panel_attr)
    assert app.content.grid_columnconfigure(0)["minsize"] == 48
    assert app.content.grid_columnconfigure(1)["minsize"] == 250
    assert _row_weights(app.content) == (85, 0, 15)


def test_settings_update_panels_refreshes_layout_weights():
    from ui.sidebar import SettingsPanel

    app = _make_fake_app()
    panel = SettingsPanel.__new__(SettingsPanel)
    panel.app = app
    panel.show_terminal_var = SimpleNamespace(get=lambda: False)
    panel.show_ai_var = SimpleNamespace(get=lambda: False)

    panel.update_panels()

    assert not app.terminal.grid_info()
    assert not app.gemini_panel.grid_info()
    assert _row_weights(app.content) == (100, 0, 0)

    panel.show_terminal_var = SimpleNamespace(get=lambda: True)
    panel.update_panels()
    assert app.terminal.grid_info()
    assert _row_weights(app.content) == (85, 15, 0)


def test_menu_bar_terminal_show_hide_refreshes_layout_weights():
    from ui import menu_bar

    app = _make_fake_app()
    bar = menu_bar.ModernMenuBar.__new__(menu_bar.ModernMenuBar)
    bar.app = app

    bar._set_terminal_visible(False)
    assert not app.terminal.grid_info()
    assert _row_weights(app.content) == (85, 0, 15)

    bar._set_terminal_visible(True)
    assert app.terminal.grid_info()
    assert _row_weights(app.content) == (70, 15, 15)


def test_task_runner_showing_terminal_refreshes_layout_weights():
    from core.tasks.task_runner import TaskRunner

    app = _make_fake_app(terminal_visible=False, gemini_visible=False)
    app.workspace_manager = SimpleNamespace(folders=[])
    app.terminal._execute_command = lambda command: None
    app._refresh_layout_weights()
    assert _row_weights(app.content) == (100, 0, 0)

    runner = TaskRunner.__new__(TaskRunner)
    runner.app = app
    runner.tasks = {"build": {"label": "build", "command": "echo ok"}}

    assert runner.execute_task("build") is True
    assert app.terminal.grid_info()
    assert _row_weights(app.content) == (85, 15, 0)


@pytest.mark.skipif(
    not os.environ.get("DISPLAY"),
    reason="Requiere un display X11 (variable DISPLAY)",
)
def test_real_tk_layout_expands_editor_and_restores_without_overlap():
    from core.editor_view import App

    app = App()
    try:
        app.geometry("1200x800+20+20")
        app.update_idletasks()
        app.update()
        # Drenar _restore_session (after 500 ms) antes de ocultar paneles:
        # restaura la vista lateral y podría reabrir el árbol a mitad del test.
        deadline = time.monotonic() + 1.0
        while time.monotonic() < deadline:
            app.update_idletasks()
            app.update()
        # La sesión restaurada puede tener paneles ocultos; normalizar a todo visible.
        app.terminal.grid()
        app.gemini_panel.grid()
        app.panel_container.grid()
        app.file_tree_visible = True
        app._refresh_layout_weights()
        app.update_idletasks()
        app.update()

        assert _row_weights(app.content) == (70, 15, 15)
        assert app.content.grid_columnconfigure(0)["minsize"] == 48
        assert app.content.grid_columnconfigure(1)["minsize"] == 250
        assert app.content.grid_columnconfigure(2)["weight"] == 1

        def editor_cell() -> tuple[int, int, int, int]:
            # grid_bbox refleja el layout real del gestor; winfo_y de widgets CTk
            # puede conservar geometría obsoleta tras grid_remove/grid.
            x, y, width, height = app.content.grid_bbox(row=0, column=2)
            return x, y, width, height

        base_x, _, base_width, base_height = editor_cell()

        app.toggle_terminal()
        app.update_idletasks()
        app.update()
        assert _row_weights(app.content) == (85, 0, 15)
        height_no_terminal = editor_cell()[3]
        assert height_no_terminal > base_height

        app.toggle_gemini()
        app.update_idletasks()
        app.update()
        assert _row_weights(app.content) == (100, 0, 0)
        height_only_editor = editor_cell()[3]
        assert height_only_editor > height_no_terminal

        app.toggle_file_tree()
        app.update_idletasks()
        app.update()
        assert app.content.grid_columnconfigure(1)["minsize"] == 0
        width_no_tree = editor_cell()[2]
        assert width_no_tree > base_width

        # Restaurar todos y comprobar ausencia de solapamientos
        app.toggle_file_tree()
        app.toggle_terminal()
        app.toggle_gemini()
        app.update_idletasks()
        app.update()

        assert _row_weights(app.content) == (70, 15, 15)
        assert app.content.grid_columnconfigure(0)["minsize"] == 48
        assert app.content.grid_columnconfigure(1)["minsize"] == 250

        back_x, _, back_width, back_height = editor_cell()
        assert (back_x, back_width, back_height) == (base_x, base_width, base_height)
        bbox_editor, bbox_term, bbox_gemini = (
            app.content.grid_bbox(row=row, column=2) for row in range(3)
        )
        bbox_panel = app.content.grid_bbox(row=0, column=1)
        assert bbox_editor[1] + bbox_editor[3] == bbox_term[1]
        assert bbox_term[1] + bbox_term[3] == bbox_gemini[1]
        assert bbox_panel[0] + bbox_panel[2] == back_x
    finally:
        app.destroy()
