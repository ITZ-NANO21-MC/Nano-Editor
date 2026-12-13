"""T-094: tabla única de atajos, sin duplicados y con ayuda generada."""
import core.shortcuts as shortcuts
from core.shortcuts import binding_for, duplicates, format_help


def test_no_duplicate_bindings():
    assert duplicates() == []


def test_ctrl_l_only_extract_variable():
    assert binding_for("extract_variable") == "<Control-l>"
    assert binding_for("ai_completion") != "<Control-l>"


def test_ai_completion_remapped():
    assert binding_for("ai_completion") == "<Control-Alt-l>"


def test_duplicates_detects_case_variants(monkeypatch):
    monkeypatch.setattr(shortcuts, "SHORTCUTS", (
        shortcuts.Shortcut("<Control-L>", "a", "A"),
        shortcuts.Shortcut("<Control-l>", "b", "B"),
    ))
    assert shortcuts.duplicates() == ["<control-l>"]


def test_help_generated_from_table():
    help_text = format_help()
    assert "Ctrl+L - Extraer variable" in help_text
    assert "Ctrl+Alt+L - Sugerencia de IA" in help_text
    assert "Ctrl+Shift+A - Asistente IA" in help_text
    assert "Ctrl+, - Configuración" in help_text
    assert "Ctrl+Shift+Space - Sugerencias de snippets" in help_text
    assert "Ctrl+Click - Ir a definición" in help_text
    assert "View → Toggle Terminal" in help_text
