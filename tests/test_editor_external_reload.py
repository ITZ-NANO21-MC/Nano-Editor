"""Tests TDD para T-093: recarga automática y detección de conflicto externo."""
import os
import queue
import threading
import time
import tkinter
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest


def _write_and_bump(path, content: str) -> None:
    """Escribe contenido garantizando un mtime_ns distinto en filesystems rápidos."""
    old_sig = None
    if os.path.exists(path):
        st = os.stat(path)
        old_sig = (st.st_mtime_ns, st.st_size)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    st = os.stat(path)
    if old_sig == (st.st_mtime_ns, st.st_size):
        os.utime(path, ns=(st.st_atime_ns, st.st_mtime_ns + 1_000_000_000))


def test_get_file_signature_handles_valid_missing_and_directory(tmp_path):
    from core.tab_manager import get_file_signature

    f = tmp_path / "sample.py"
    f.write_text("x = 1\n", encoding="utf-8")

    sig = get_file_signature(str(f))
    assert isinstance(sig, tuple) and len(sig) == 2
    assert sig[1] == f.stat().st_size
    assert get_file_signature(str(tmp_path / "missing.py")) is None
    assert get_file_signature(str(tmp_path)) is None
    assert get_file_signature(None) is None
    assert get_file_signature("ruta\x00invalida.py") is None


def test_scan_external_changes_clean_dirty_missing_and_unreadable(tmp_path):
    from core.tab_manager import get_file_signature, scan_tabs_for_external_changes

    clean = tmp_path / "clean.py"
    dirty = tmp_path / "dirty.py"
    gone = tmp_path / "gone.py"
    bad_utf8 = tmp_path / "bad.py"
    same = tmp_path / "same.py"

    clean.write_text("v1\n", encoding="utf-8")
    dirty.write_text("v1\n", encoding="utf-8")
    gone.write_text("v1\n", encoding="utf-8")
    bad_utf8.write_text("v1\n", encoding="utf-8")
    same.write_text("ok\n", encoding="utf-8")

    clean_old = get_file_signature(str(clean))
    dirty_old = get_file_signature(str(dirty))
    gone_old = get_file_signature(str(gone))
    bad_old = get_file_signature(str(bad_utf8))
    same_sig = get_file_signature(str(same))

    # Cambios externos
    _write_and_bump(clean, "v2 actualizada\n")
    _write_and_bump(dirty, "v2 externa\n")
    gone.unlink()
    bad_utf8.write_bytes(b"\xff\xfe\x00\x80")

    entries = [
        ("t_clean", str(clean), clean_old, False),
        ("t_dirty", str(dirty), dirty_old, True),
        ("t_gone", str(gone), gone_old, False),
        ("t_bad", str(bad_utf8), bad_old, False),
        ("t_same", str(same), same_sig, False),
        ("t_new", str(same), None, False),
    ]

    results = scan_tabs_for_external_changes(entries)
    by_token = {r["token"]: r for r in results}

    assert by_token["t_clean"]["status"] == "reload"
    assert by_token["t_clean"]["content"] == "v2 actualizada\n"
    assert by_token["t_dirty"]["status"] == "conflict"
    assert "content" not in by_token["t_dirty"]
    assert by_token["t_gone"]["status"] == "missing"
    assert by_token["t_bad"]["status"] == "unreadable"
    assert by_token["t_same"]["status"] == "unchanged"
    assert by_token["t_new"]["status"] == "baseline"
    assert by_token["t_new"]["signature"] == same_sig


def test_scan_reload_uses_signature_of_opened_file(tmp_path):
    from core.tab_manager import get_file_signature, scan_tabs_for_external_changes

    f = tmp_path / "race.py"
    f.write_text("v1\n", encoding="utf-8")
    old_sig = get_file_signature(str(f))
    _write_and_bump(f, "v2 estable\n")
    actual_sig = get_file_signature(str(f))

    with patch("core.tab_manager.get_file_signature", return_value=(999, 999)):
        results = scan_tabs_for_external_changes([("t1", str(f), old_sig, False)])

    assert results[0]["status"] == "reload"
    assert results[0]["content"] == "v2 estable\n"
    assert results[0]["signature"] == actual_sig


def test_scan_external_changes_handles_permission_error(tmp_path):
    from core.tab_manager import get_file_signature, scan_tabs_for_external_changes

    f = tmp_path / "secret.py"
    f.write_text("v1\n", encoding="utf-8")
    old_sig = get_file_signature(str(f))
    _write_and_bump(f, "v2\n")

    with patch("builtins.open", side_effect=PermissionError("denied")):
        results = scan_tabs_for_external_changes([("t1", str(f), old_sig, False)])

    assert len(results) == 1
    assert results[0]["status"] == "unreadable"


class _EditorStub(tkinter.Text):
    """Text con la superficie mínima que usa TabManager."""

    file_path = None

    def highlight_text(self):
        pass


@pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="Requiere display X11")
def test_reload_tab_preserves_cursor_scroll_and_clean_state():
    from core.tab_manager import EditorTab, TabManager

    root = tkinter.Tk()
    text = _EditorStub(root, undo=True, height=5, width=40)
    text.pack()
    root.update()
    initial = "\n".join(f"linea {i}" for i in range(1, 51))
    updated = "\n".join(f"linea {i} editada" for i in range(1, 51))

    tab = EditorTab("/tmp/demo.py")
    tab.content = initial
    tab.modified = False
    tab.cursor_position = "20.3"
    tab.scroll_position = 0.0

    fake = SimpleNamespace(
        tabs=[tab],
        current_tab_index=0,
        text_area=text,
        line_numbers=None,
        update_tab_title=MagicMock(),
    )
    try:
        TabManager._load_current_tab(fake)
        text.mark_set("insert", "25.4")
        text.yview_moveto(0.4)
        root.update()
        expected_scroll = text.yview()[0]
        expected_top = text.index("@0,0")

        TabManager.reload_tab(fake, 0, updated, signature=(123, len(updated)))
        root.update()

        assert text.get("1.0", "end-1c") == updated
        assert tab.content == updated
        assert tab.modified is False
        assert tab.disk_signature == (123, len(updated))
        assert text.index("insert") == "25.4"
        assert abs(text.yview()[0] - expected_scroll) < 0.05
        assert text.index("@0,0") == expected_top
        assert bool(text.edit_modified()) is False
        assert getattr(text, "_suppress_modified_event", False) is False
        with pytest.raises(tkinter.TclError):
            text.edit_undo()
        fake.update_tab_title.assert_called_with(0)
    finally:
        text.destroy()
        root.destroy()


@pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="Requiere display X11")
def test_reload_background_tab_does_not_overwrite_active_editor():
    from core.tab_manager import EditorTab, TabManager

    root = tkinter.Tk()
    root.withdraw()
    text = _EditorStub(root, undo=True)
    active_tab = EditorTab("/tmp/active.py")
    active_tab.content = "activo"
    bg_tab = EditorTab("/tmp/bg.py")
    bg_tab.content = "viejo"

    fake = SimpleNamespace(
        tabs=[active_tab, bg_tab],
        current_tab_index=0,
        text_area=text,
        line_numbers=None,
        update_tab_title=MagicMock(),
    )
    try:
        TabManager._load_current_tab(fake)
        TabManager.reload_tab(fake, 1, "nuevo", signature=(999, 5))

        assert text.get("1.0", "end-1c") == "activo"
        assert bg_tab.content == "nuevo"
        assert bg_tab.modified is False
        assert bg_tab.disk_signature == (999, 5)
        fake.update_tab_title.assert_called_with(1)
    finally:
        text.destroy()
        root.destroy()


def _make_fake_app(tabs, current_index=0):
    from core.editor_view import App

    tab_manager = MagicMock()
    tab_manager.tabs = list(tabs)
    tab_manager.current_tab_index = current_index
    tab_manager.text_area = SimpleNamespace(
        get=lambda _start, _end: (
            tab_manager.tabs[tab_manager.current_tab_index].content
            if tab_manager.tabs
            else ""
        )
    )

    status_bar = MagicMock()
    notifications = []
    scheduled = []

    fake = SimpleNamespace(
        tab_manager=tab_manager,
        status_bar=status_bar,
        _closing=False,
        _external_check_inflight=False,
        _external_results=queue.Queue(),
        _external_drain_after=None,
        _show_user_notification=lambda msg, kind="info": notifications.append((kind, msg)),
        update_status_bar=MagicMock(),
        after=lambda _ms, fn: (scheduled.append(fn), len(scheduled))[1],
    )
    fake._apply_external_changes = lambda results: App._apply_external_changes(fake, results)
    fake._drain_external_results = lambda: App._drain_external_results(fake)
    fake._tab_has_unsaved_changes = (
        lambda tab: App._tab_has_unsaved_changes(fake, tab)
    )
    fake._notify_external_conflict = (
        lambda tab, index, sig: App._notify_external_conflict(fake, tab, index, sig)
    )
    fake._notifications = notifications
    fake._scheduled = scheduled
    return fake


def test_app_applies_reload_and_updates_status_bar(tmp_path):
    from core.editor_view import App
    from core.tab_manager import EditorTab, get_file_signature

    f = tmp_path / "app_clean.py"
    f.write_text("v1\n", encoding="utf-8")
    tab = EditorTab(str(f))
    tab.content = "v1\n"
    tab.modified = False
    tab.disk_signature = get_file_signature(str(f))

    _write_and_bump(f, "v2\n")
    fake = _make_fake_app([tab], current_index=0)

    App.check_external_changes(fake, background=False)

    fake.tab_manager.reload_tab.assert_called_once()
    args, kwargs = fake.tab_manager.reload_tab.call_args
    assert args == (0, "v2\n")
    assert kwargs["signature"] == get_file_signature(str(f))
    assert tab.modified is False
    fake.status_bar.set_file_path.assert_called()
    assert "app_clean.py" in fake.status_bar.set_file_path.call_args[0][0]
    assert fake._external_check_inflight is False


def test_app_ignores_stale_reload_when_tab_became_dirty(tmp_path):
    from core.editor_view import App
    from core.tab_manager import EditorTab

    f = tmp_path / "race.py"
    f.write_text("v1\n", encoding="utf-8")
    tab = EditorTab(str(f))
    tab.content = "edicion local"
    tab.modified = True
    tab.disk_signature = (1, 3)

    fake = _make_fake_app([tab], current_index=0)
    App._apply_external_changes(
        fake,
        [
            {
                "token": tab,
                "path": str(f),
                "status": "reload",
                "snapshot_signature": (1, 3),
                "signature": (2, 4),
                "content": "externo",
            }
        ],
    )

    fake.tab_manager.reload_tab.assert_not_called()
    assert tab.content == "edicion local"
    assert len(fake._notifications) == 1
    assert fake._notifications[0][0] == "warning"


def test_app_dirty_conflict_warns_once_without_overwriting(tmp_path):
    from core.editor_view import App
    from core.tab_manager import EditorTab, get_file_signature

    f = tmp_path / "conflict.py"
    f.write_text("v1\n", encoding="utf-8")
    tab = EditorTab(str(f))
    tab.content = "cambios locales sin guardar"
    tab.modified = True
    tab.disk_signature = get_file_signature(str(f))

    _write_and_bump(f, "cambios externos\n")
    fake = _make_fake_app([tab], current_index=0)

    App.check_external_changes(fake, background=False)
    App.check_external_changes(fake, background=False)

    fake.tab_manager.reload_tab.assert_not_called()
    assert tab.content == "cambios locales sin guardar"
    assert len(fake._notifications) == 1
    kind, msg = fake._notifications[0]
    assert kind == "warning"
    assert "conflict.py" in msg
    assert "conflicto" in msg.lower() or "sin guardar" in msg.lower()


def test_app_background_check_uses_queue_and_applies_in_tk_thread(tmp_path):
    from core.editor_view import App
    from core.tab_manager import EditorTab, get_file_signature

    f = tmp_path / "async.py"
    f.write_text("v1\n", encoding="utf-8")
    tab = EditorTab(str(f))
    tab.content = "v1\n"
    tab.modified = False
    tab.disk_signature = get_file_signature(str(f))
    _write_and_bump(f, "v2\n")

    fake = _make_fake_app([tab], current_index=0)
    caller_thread = threading.get_ident()
    applied_threads = []
    original_apply = fake._apply_external_changes

    def _capture_apply(results):
        applied_threads.append(threading.get_ident())
        original_apply(results)

    fake._apply_external_changes = _capture_apply

    App.check_external_changes(fake, background=True)
    assert len(fake._scheduled) == 1, "debe programar el drenaje en el hilo de Tk"

    deadline = time.monotonic() + 3.0
    while fake._external_results.empty() and time.monotonic() < deadline:
        time.sleep(0.01)
    assert not fake._external_results.empty()
    fake.tab_manager.reload_tab.assert_not_called()

    fake._scheduled.pop(0)()
    assert applied_threads == [caller_thread]
    fake.tab_manager.reload_tab.assert_called_once()


def test_app_discards_stale_conflict_and_missing_results(tmp_path):
    from core.editor_view import App
    from core.tab_manager import EditorTab

    f = tmp_path / "stale.py"
    f.write_text("v1\n", encoding="utf-8")
    tab = EditorTab(str(f))
    tab.content = "cambios locales"
    tab.modified = True
    tab.disk_signature = (9, 9)

    fake = _make_fake_app([tab], current_index=0)
    App._apply_external_changes(
        fake,
        [
            {
                "token": tab,
                "path": str(f),
                "status": "conflict",
                "snapshot_signature": (1, 1),
                "signature": (2, 2),
            },
            {
                "token": tab,
                "path": str(f),
                "status": "missing",
                "snapshot_signature": (1, 1),
            },
        ],
    )

    assert fake._notifications == []
    assert tab.external_conflict_signature is None
    assert tab.external_missing_notified is False


def test_save_file_records_disk_signature_to_avoid_self_reload(tmp_path):
    from core.editor_view import App
    from core.tab_manager import EditorTab, get_file_signature

    f = tmp_path / "saved.py"
    f.write_text("v1\n", encoding="utf-8")
    tab = EditorTab(str(f))
    tab.content = "v1\n"
    tab.modified = True
    tab.disk_signature = (1, 1)

    fake = _make_fake_app([tab], current_index=0)
    fake.tab_manager.get_current_tab = lambda: tab
    fake.tab_manager.text_area.get = lambda _s, _e: "nuevo contenido guardado\n"
    fake.feedback = MagicMock()

    App.save_file(fake)

    assert tab.modified is False
    assert tab.disk_signature == get_file_signature(str(f))
    App.check_external_changes(fake, background=False)
    fake.tab_manager.reload_tab.assert_not_called()
    assert fake._notifications == []


def test_app_missing_and_unreadable_notify_once_without_exceptions(tmp_path):
    from core.editor_view import App
    from core.tab_manager import EditorTab

    gone = tmp_path / "gone.py"
    bad = tmp_path / "bad.py"
    tab_gone = EditorTab(str(gone))
    tab_gone.content = "keep me"
    tab_gone.disk_signature = (10, 7)

    tab_bad = EditorTab(str(bad))
    tab_bad.content = "keep bad"
    tab_bad.disk_signature = (10, 8)

    fake = _make_fake_app([tab_gone, tab_bad], current_index=0)
    results = [
        {"token": tab_gone, "path": str(gone), "status": "missing", "snapshot_signature": (10, 7)},
        {"token": tab_bad, "path": str(bad), "status": "unreadable", "snapshot_signature": (10, 8)},
    ]

    App._apply_external_changes(fake, results)
    App._apply_external_changes(fake, results)

    fake.tab_manager.reload_tab.assert_not_called()
    assert tab_gone.content == "keep me"
    assert tab_bad.content == "keep bad"
    assert len(fake._notifications) == 2
    assert all(kind == "warning" for kind, _ in fake._notifications)


def test_app_dirty_safeguard_blocks_reload_even_without_modified_flag(tmp_path):
    from core.editor_view import App
    from core.tab_manager import EditorTab, get_file_signature

    f = tmp_path / "safeguard.py"
    f.write_text("v1\n", encoding="utf-8")
    tab = EditorTab(str(f))
    tab.content = "v1\n"
    tab.modified = False
    tab.disk_signature = get_file_signature(str(f))
    _write_and_bump(f, "v2\n")

    fake = _make_fake_app([tab], current_index=0)
    fake.tab_manager.text_area = SimpleNamespace(get=lambda _s, _e: "v1\nlocal\n")

    App.check_external_changes(fake, background=False)

    fake.tab_manager.reload_tab.assert_not_called()
    assert tab.content == "v1\n"
    assert len(fake._notifications) == 1
    assert fake._notifications[0][0] == "warning"


@pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="Requiere display X11")
def test_real_editor_typing_marks_modified_and_blocks_external_reload(tmp_path):
    import customtkinter as ctk

    from core.editor_view import App
    from core.tab_manager import TabManager, get_file_signature

    f = tmp_path / "real.py"
    f.write_text("v1\n", encoding="utf-8")
    root = ctk.CTk()
    root.withdraw()
    manager = TabManager(root)
    manager.text_area.highlight_text_async = lambda: None
    try:
        tab = manager.get_current_tab()
        tab.file_path = str(f)
        tab.content = "v1\n"
        tab.modified = False
        manager._load_current_tab()
        root.update()
        assert tab.disk_signature == get_file_signature(str(f))
        assert tab.modified is False

        manager.text_area.insert("end-1c", "local\n")
        root.update()
        assert tab.modified is True

        _write_and_bump(f, "v2 externa\n")
        notifications = []
        fake = SimpleNamespace(
            tab_manager=manager,
            status_bar=MagicMock(),
            _closing=False,
            _external_check_inflight=False,
            _external_results=queue.Queue(),
            _external_drain_after=None,
            _show_user_notification=lambda msg, kind="info": notifications.append((kind, msg)),
            update_status_bar=MagicMock(),
            after=lambda _ms, fn: 0,
        )
        fake._apply_external_changes = lambda results: App._apply_external_changes(fake, results)
        fake._drain_external_results = lambda: App._drain_external_results(fake)
        fake._tab_has_unsaved_changes = (
            lambda tab_: App._tab_has_unsaved_changes(fake, tab_)
        )
        fake._notify_external_conflict = (
            lambda tab_, idx, sig: App._notify_external_conflict(fake, tab_, idx, sig)
        )

        App.check_external_changes(fake, background=False)

        assert manager.text_area.get("1.0", "end-1c") == "v1\nlocal\n"
        assert tab.modified is True
        assert len(notifications) == 1
        assert notifications[0][0] == "warning"
        assert "real.py" in notifications[0][1]
    finally:
        manager.destroy()
        root.destroy()


def test_focus_in_triggers_external_check_and_ignores_child_widgets():
    from core.editor_view import App

    calls = []
    fake = SimpleNamespace(check_external_changes=lambda: calls.append(1))

    App._on_window_focus_in(fake, None)
    App._on_window_focus_in(fake, SimpleNamespace(widget=fake))
    App._on_window_focus_in(fake, SimpleNamespace(widget=object()))

    assert len(calls) == 2


def test_close_cancels_external_poll_and_drain_timers():
    from core.editor_view import App

    canceled = []
    fake = SimpleNamespace(
        _closing=False,
        _external_poll_after="poll-id",
        _external_drain_after="drain-id",
        after_cancel=lambda after_id: canceled.append(after_id),
        session_manager=MagicMock(),
        destroy=MagicMock(),
    )

    App._on_close(fake)

    assert fake._closing is True
    assert canceled == ["poll-id", "drain-id"]
    assert fake._external_poll_after is None
    assert fake._external_drain_after is None
    fake.session_manager.save_session.assert_called_once()
    fake.destroy.assert_called_once()
