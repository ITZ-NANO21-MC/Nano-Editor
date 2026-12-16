"""T-111: navegación (scroll) en el menú contextual largo."""
import os
import tkinter as tk

import pytest

pytestmark = pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="Requiere display X11")

from ui.editor_context_menu import EditorContextMenu


def _labels(menu):
    return [
        menu.menu.entrycget(i, "label")
        for i in range(menu.menu.index("end") + 1)
        if menu.menu.type(i) != "separator"
    ]


def _index(menu, label):
    """Índice real del menú (los separadores también cuentan)."""
    for i in range(menu.menu.index("end") + 1):
        if menu.menu.type(i) != "separator" and menu.menu.entrycget(i, "label") == label:
            return i
    raise AssertionError(f"{label} no está en el menú")


def test_todas_las_entradas_estan_accesibles():
    root = tk.Tk()
    root.withdraw()
    widget = tk.Text(root)
    menu = EditorContextMenu(widget)

    assert len(menu.all_labels()) == 25
    assert "Generar docstring" in menu.all_labels()

    menu.destroy()
    root.destroy()


def test_menu_muestra_controles_de_desplazamiento():
    root = tk.Tk()
    root.withdraw()
    widget = tk.Text(root)
    menu = EditorContextMenu(widget)

    labels = _labels(menu)
    assert "▼ Más opciones" in labels
    assert "Página 1/2" in labels
    assert "Generar docstring" not in labels

    menu.destroy()
    root.destroy()


def test_navegacion_mantiene_menu_posteado(monkeypatch):
    root = tk.Tk()
    root.withdraw()
    widget = tk.Text(root)
    menu = EditorContextMenu(widget)
    monkeypatch.setattr(menu.menu, "tk_popup", lambda x, y: None)

    menu.show(10, 10)
    menu.menu.invoke(_index(menu, "▼ Más opciones"))
    root.update()

    assert menu.hidden is False
    assert widget.context_menu is menu
    assert "Generar docstring" in _labels(menu)

    menu.destroy()
    root.destroy()


def test_navegacion_con_callback_reabre_en_la_pagina_destino(monkeypatch):
    root = tk.Tk()
    root.withdraw()
    widget = tk.Text(root)
    calls = []
    menu = EditorContextMenu(widget, on_repage=lambda x, y, p: calls.append((x, y, p)))
    monkeypatch.setattr(menu.menu, "tk_popup", lambda x, y: None)

    menu.show(10, 20)
    menu.menu.invoke(_index(menu, "▼ Más opciones"))
    root.update()

    assert calls == [(10, 20, 1)]

    menu.destroy()
    root.destroy()


def test_unmap_cierra_y_programa_destruccion(monkeypatch):
    root = tk.Tk()
    root.withdraw()
    widget = tk.Text(root)
    menu = EditorContextMenu(widget)
    monkeypatch.setattr(menu.menu, "tk_popup", lambda x, y: None)
    destroyed = []
    monkeypatch.setattr(menu.menu, "destroy", lambda: destroyed.append(1))

    menu.show(10, 10)
    menu._on_unmap()
    root.update()

    assert menu.hidden is True
    assert widget.context_menu is None
    assert destroyed == [1]

    root.destroy()


def test_desplazamiento_lleva_a_la_segunda_pagina():
    root = tk.Tk()
    root.withdraw()
    widget = tk.Text(root)
    menu = EditorContextMenu(widget)

    menu.menu.invoke(_index(menu, "▼ Más opciones"))
    labels = _labels(menu)

    assert "Generar docstring" in labels
    assert "Deshacer" not in labels
    assert "▲ Anterior" in labels
    assert "Página 2/2" in labels

    menu.destroy()
    root.destroy()
