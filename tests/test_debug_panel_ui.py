"""Validación funcional del panel de debugger (T-H003).

Se salta si no hay `DISPLAY`. Ejecutar con:

    Xvfb :99 -screen 0 1280x900x24 &
    DISPLAY=:99 pytest tests/test_debug_panel_ui.py -q
"""
import os
import tkinter as tk

import pytest

pytestmark = pytest.mark.skipif(
    not os.environ.get("DISPLAY"),
    reason="Requiere un display X11 (variable DISPLAY)",
)


@pytest.fixture
def panel_env(tmp_path):
    """Panel de debugger montado sobre una app simulada."""
    from ui.debug_panel import DebugPanel

    root = tk.Tk()
    root.withdraw()

    launch_dir = tmp_path / ".nano"
    launch_dir.mkdir()
    (launch_dir / "launch.json").write_text(
        '{"version": "0.2.0", "configurations": ['
        '{"name": "Run script", "type": "python", "program": "app.py"}]}'
    )

    opened = []

    class FakeWorkspaceManager:
        def get_folders(self):
            return [str(tmp_path)]

    class FakeTabManager:
        def __init__(self, master):
            self.text_area = tk.Text(master)
            self.text_area.insert("1.0", "\n".join(f"linea {i}" for i in range(1, 101)))

        def get_current_tab(self):
            return None

    class FakeApp:
        def __init__(self, master):
            self.workspace_manager = FakeWorkspaceManager()
            self.tab_manager = FakeTabManager(master)
            self.feedback = None

        def open_file_at_line(self, path, line):
            opened.append((path, line))

    app = FakeApp(root)
    panel = DebugPanel(root, app)
    root.update_idletasks()

    yield panel, app, opened, tmp_path

    try:
        root.destroy()
    except Exception:
        pass


def _labels(parent):
    """Texto de todas las etiquetas bajo un contenedor."""
    texts = []
    for child in parent.winfo_children():
        try:
            value = child.cget("text")
            if value:
                texts.append(str(value))
        except Exception:
            pass
        texts.extend(_labels(child))
    return texts


def test_launch_configurations_are_loaded(panel_env):
    panel, app, opened, tmp_path = panel_env
    names = [c.name for c in panel.launch_manager.get_configurations()]
    assert "Run script" in names
    assert "Run script" in panel.config_menu.get()


def test_variables_view_is_populated(panel_env):
    panel, app, opened, tmp_path = panel_env
    panel.set_variables_text("{'name': 'nano', 'count': 3, 'items': [1, 2]}")
    panel.update_idletasks()

    texts = _labels(panel.var_scroll)
    assert any("name" in t for t in texts)
    assert any("nano" in t for t in texts)
    assert any("count" in t for t in texts)


def test_call_stack_view_is_populated(panel_env):
    panel, app, opened, tmp_path = panel_env
    # Formato real de `pdb` (comando `w`).
    panel.set_call_stack_text(
        '> /tmp/app.py(12)<module>()\n'
        '  /tmp/app.py(5)main()\n'
    )
    panel.update_idletasks()

    texts = _labels(panel.cs_scroll)
    assert any("app.py" in t for t in texts)
    assert any("main" in t for t in texts)
    # El frame actual se marca con "▶".
    assert any(t.startswith("▶") for t in texts)


def test_call_stack_accepts_traceback_format(panel_env):
    """También se acepta el formato de traceback estándar."""
    panel, app, opened, tmp_path = panel_env
    panel.set_call_stack_text(
        '  File "/tmp/app.py", line 12, in <module>\n'
        '  File "/tmp/app.py", line 5, in main\n'
    )
    panel.update_idletasks()

    texts = _labels(panel.cs_scroll)
    assert any("app.py:12" in t for t in texts)
    assert any("main" in t for t in texts)


def test_breakpoint_list_is_rendered(panel_env):
    panel, app, opened, tmp_path = panel_env
    target = str(tmp_path / "app.py")
    panel.bp_manager.add_breakpoint(target, 7)
    panel.update_idletasks()

    texts = _labels(panel.bp_scroll)
    assert any("app.py:7" in t for t in texts)


def test_current_line_is_highlighted_in_editor(panel_env):
    panel, app, opened, tmp_path = panel_env
    panel.highlight_current_line(42)
    panel.update_idletasks()

    ranges = app.tab_manager.text_area.tag_ranges("debug_current")
    assert ranges, "no se aplicó el resaltado de la línea actual"

    panel.clear_inspection()
    panel.update_idletasks()
    assert not app.tab_manager.text_area.tag_ranges("debug_current")


def test_debug_console_receives_output(panel_env):
    panel, app, opened, tmp_path = panel_env
    panel.append_output("ejecutando prueba")
    panel.update_idletasks()

    content = panel.output_text.get("1.0", "end")
    assert "ejecutando prueba" in content
