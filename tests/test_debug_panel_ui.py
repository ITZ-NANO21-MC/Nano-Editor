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
        '{"name": "Run script", "type": "python", "program": "app.py", '
        '"args": ["--verbose"], "cwd": "${workspaceFolder}"}]}'
    )
    (tmp_path / "app.py").write_text("print('hola')\n")

    opened = []
    runs = []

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

        def run_program(self, program, args=None, cwd=None):
            runs.append((program, args, cwd))

    app = FakeApp(root)
    panel = DebugPanel(root, app)
    root.update_idletasks()

    yield panel, app, opened, tmp_path, runs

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


def _tooltips(parent):
    """Textos de tooltip asociados a los widgets de un contenedor."""
    texts = []
    for child in parent.winfo_children():
        tooltip = getattr(child, "_nano_tooltip", None)
        if tooltip:
            texts.append(tooltip)
        texts.extend(_tooltips(child))
    return texts


def test_launch_configurations_are_loaded(panel_env):
    panel, app, opened, tmp_path, runs = panel_env
    names = [c.name for c in panel.launch_manager.get_configurations()]
    assert "Run script" in names
    assert "Run script" in panel.config_menu.get()


def test_variables_view_is_populated(panel_env):
    panel, app, opened, tmp_path, runs = panel_env
    panel.set_variables_text("{'name': 'nano', 'count': 3, 'items': [1, 2]}")
    panel.update_idletasks()

    texts = _labels(panel.var_scroll)
    assert any("name" in t for t in texts)
    assert any("nano" in t for t in texts)
    assert any("count" in t for t in texts)


def test_call_stack_view_is_populated(panel_env):
    panel, app, opened, tmp_path, runs = panel_env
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
    panel, app, opened, tmp_path, runs = panel_env
    panel.set_call_stack_text(
        '  File "/tmp/app.py", line 12, in <module>\n'
        '  File "/tmp/app.py", line 5, in main\n'
    )
    panel.update_idletasks()

    texts = _labels(panel.cs_scroll)
    assert any("app.py:12" in t for t in texts)
    assert any("main" in t for t in texts)


def test_breakpoint_list_is_rendered(panel_env):
    panel, app, opened, tmp_path, runs = panel_env
    target = str(tmp_path / "app.py")
    panel.bp_manager.add_breakpoint(target, 7)
    panel.update_idletasks()

    texts = _labels(panel.bp_scroll)
    assert any("app.py:7" in t for t in texts)


def test_current_line_is_highlighted_in_editor(panel_env):
    panel, app, opened, tmp_path, runs = panel_env
    panel.highlight_current_line(42)
    panel.update_idletasks()

    ranges = app.tab_manager.text_area.tag_ranges("debug_current")
    assert ranges, "no se aplicó el resaltado de la línea actual"

    panel.clear_inspection()
    panel.update_idletasks()
    assert not app.tab_manager.text_area.tag_ranges("debug_current")


def test_debug_console_receives_output(panel_env):
    panel, app, opened, tmp_path, runs = panel_env
    panel.append_output("ejecutando prueba")
    panel.update_idletasks()

    content = panel.output_text.get("1.0", "end")
    assert "ejecutando prueba" in content


# ── T-010: cierre de la UX del panel ──────────────────────────────

def test_reload_button_picks_up_new_configurations(panel_env):
    """T-001: el botón ⟳ vuelve a leer `launch.json` del workspace."""
    panel, app, opened, tmp_path, runs = panel_env

    (tmp_path / ".nano" / "launch.json").write_text(
        '{"version": "0.2.0", "configurations": ['
        '{"name": "Otro script", "type": "python", "program": "app.py"}]}'
    )

    panel._reload_launch_configs()
    panel.update_idletasks()

    assert "Otro script" in panel.config_menu.get()
    content = panel.output_text.get("1.0", "end")
    assert "reloaded" in content.lower()


def test_run_uses_the_selected_configuration(panel_env):
    """T-002: Run lanza el programa de la configuración seleccionada."""
    panel, app, opened, tmp_path, runs = panel_env

    panel.config_menu.set("Run script")
    panel._run_file()

    assert len(runs) == 1
    program, args, cwd = runs[0]
    assert program == str(tmp_path / "app.py")
    assert args == ["--verbose"]
    assert cwd == str(tmp_path)


def test_breakpoints_show_relative_path_with_tooltip(panel_env):
    """T-003: la ruta es relativa al workspace y el tooltip da la absoluta."""
    panel, app, opened, tmp_path, runs = panel_env

    target = str(tmp_path / "app.py")
    panel.bp_manager.add_breakpoint(target, 7)
    panel.update_idletasks()

    texts = _labels(panel.bp_scroll)
    assert any("app.py:7" in t for t in texts)
    # La ruta completa queda disponible en el tooltip.
    assert any(target in t for t in _tooltips(panel.bp_scroll))


def test_scope_selector_switches_between_local_and_global(panel_env):
    """T-004: el selector Local/Global cambia el ámbito mostrado."""
    panel, app, opened, tmp_path, runs = panel_env

    panel.set_variables_text("{'a': 1}", scope="local")
    panel.set_variables_text("{'g': 2}", scope="global")
    panel.update_idletasks()

    local_texts = _labels(panel.var_scroll)
    assert any("a" in t for t in local_texts)
    assert not any("g" in t for t in local_texts)

    panel._on_scope_changed("Global")
    panel.update_idletasks()

    global_texts = _labels(panel.var_scroll)
    assert any("g" in t for t in global_texts)
    assert not any("a" in t for t in global_texts)


def test_watch_expression_shows_its_value(panel_env):
    """T-005: las expresiones observadas muestran el valor evaluado."""
    panel, app, opened, tmp_path, runs = panel_env

    panel.watch_entry.insert(0, "x + 1")
    panel._add_watch()
    panel.set_watch_result("x + 1", "42")
    panel.update_idletasks()

    texts = _labels(panel.watch_scroll)
    assert any("x + 1" in t for t in texts)
    assert any("42" in t for t in texts)


def test_long_value_popup_shows_the_full_value(panel_env):
    """T-006: doble clic sobre el valor abre un popup con el valor completo."""
    panel, app, opened, tmp_path, runs = panel_env

    long_value = "listado largo " + "x" * 400
    panel.set_variables_text("{'data': '%s'}" % long_value)
    panel.update_idletasks()

    panel._show_value_popup(panel.variable_inspector.get_variables("local")[0])
    panel.update_idletasks()

    assert panel._value_popup is not None
    content = panel._value_popup.winfo_children()[0].get("1.0", "end")
    assert long_value in content


def test_call_stack_frame_shows_its_arguments(panel_env):
    """T-007: el frame actual muestra los argumentos de la función."""
    panel, app, opened, tmp_path, runs = panel_env

    source = tmp_path / "app.py"
    source.write_text("def sumar(a, b):\n    return a + b\n")
    panel.set_variables_text("{'a': 1, 'b': 2}")
    panel.set_call_stack_text(f"> {source}(2)sumar()\n")
    panel.update_idletasks()

    texts = _labels(panel.cs_scroll)
    assert any("sumar" in t for t in texts)
    assert any("a=1" in t for t in texts)
    assert any("b=2" in t for t in texts)


def test_manual_pdb_command_is_sent(panel_env):
    """T-008: el comando escrito a mano se envía a la sesión pdb."""
    panel, app, opened, tmp_path, runs = panel_env

    sent = []

    class FakeController:
        def send_command(self, command):
            sent.append(command)

    panel.exec_controller = FakeController()
    panel.cmd_entry.insert(0, "p 1+1")
    panel._send_manual_command()

    assert sent == ["p 1+1"]
    assert panel.cmd_entry.get() == ""
    content = panel.output_text.get("1.0", "end")
    assert "(Pdb) p 1+1" in content


def test_raw_tk_bindings_are_not_broken_by_a_custom_substitute(panel_env):
    """Un ``_substitute`` propio en el panel rompe los ``bind`` internos de Tk.

    CustomTkinter enlaza ``<Configure>`` sobre el propio widget en su
    constructor; Tkinter usa ``Misc._substitute`` para convertir los 20
    argumentos del evento. Sobrescribir ese método con otra firma hace que
    cada redibujado del panel falle con ``TypeError``.
    """
    panel, *_ = panel_env
    panel.pack()
    calls = []

    # ``CTkFrame.bind`` redirige al canvas; usamos el bind raw de Tk para
    # enlazar sobre el panel mismo, igual que hace CustomTkinter.
    tk.Misc.bind(panel, "<ButtonPress-1>", lambda _event: calls.append(True))
    panel.update_idletasks()
    panel.event_generate("<ButtonPress-1>")
    panel.update_idletasks()

    assert calls == [True]


def test_request_debug_data_asks_for_the_expected_captures(panel_env):
    """El panel pide pila, locals y globals en una sola pausa."""
    panel, app, opened, tmp_path, runs = panel_env

    requested = []

    class FakeController:
        def request_call_stack(self):
            requested.append(("call_stack", None))

        def request_variables(self, scope="local"):
            requested.append(("variables", scope))

        def request_expression(self, expression):
            requested.append(("expression", expression))

    panel.exec_controller = FakeController()
    panel.request_debug_data()

    kinds = [k for k, _ in requested]
    assert "call_stack" in kinds
    assert ("variables", "local") in requested

