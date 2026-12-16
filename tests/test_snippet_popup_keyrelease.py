"""T-115: el popup de snippets permanece abierto al soltar Ctrl+Shift+Space."""
from types import SimpleNamespace

from core.text_area import CodeEditor


class FakePopup:
    """Doble del popup: registra filtrados y visibilidad sin crear un Toplevel."""

    def __init__(self):
        self.visible = True
        self.filter_calls = []

    def filter(self, prefix):
        self.filter_calls.append(prefix)
        return False

    def show(self):
        self.visible = True

    def hide(self):
        self.visible = False

    def winfo_viewable(self):
        return self.visible


def _editor_state(popup, prefix=""):
    return SimpleNamespace(
        _completion_poll_after=None,
        _current_word_prefix=lambda: prefix,
        snippet_popup=popup,
        completion_popup=None,
        _snippet_tags=[],
        ghost_manager=SimpleNamespace(
            active=False,
            cancel_timer=lambda: None,
            schedule_request=lambda: None,
        ),
    )


def _event(state=0, keysym="space", char=""):
    return SimpleNamespace(keysym=keysym, state=state, char=char)


def test_ctrl_shift_space_release_no_cierra_el_popup():
    popup = FakePopup()
    state = _editor_state(popup)

    CodeEditor.on_key_release(state, _event(state=0x5))  # Control + Shift

    assert popup.visible is True
    assert popup.filter_calls == []


def test_ctrl_space_release_no_cierra_el_popup():
    popup = FakePopup()
    state = _editor_state(popup)

    CodeEditor.on_key_release(state, _event(state=0x4))  # Control

    assert popup.visible is True


def test_espacio_sin_modificador_si_cierra_el_popup():
    """Regresión: escribir un espacio normal sigue descartando el popup."""
    popup = FakePopup()
    state = _editor_state(popup)

    CodeEditor.on_key_release(state, _event(state=0))

    assert popup.visible is False
