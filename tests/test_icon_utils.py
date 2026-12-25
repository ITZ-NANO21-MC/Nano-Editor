"""Regresión: caché de iconos ligado al root de Tk activo (T-092)."""
import os

import pytest

pytestmark = pytest.mark.skipif(
    not os.environ.get("DISPLAY"),
    reason="Requiere un display X11 (variable DISPLAY)",
)


def test_ctk_icon_cache_is_scoped_to_active_tk_root():
    import customtkinter as ctk

    from core import icon_utils

    first = ctk.CTk()
    first.withdraw()
    try:
        icon = icon_utils.render_ctk_icon("file-medical", fill="#CCCCCC", size=14)
        assert icon is not None
        btn = ctk.CTkButton(first, image=icon, text="+")
        btn.pack()
        first.update_idletasks()
    finally:
        first.destroy()

    second = ctk.CTk()
    second.withdraw()
    try:
        icon2 = icon_utils.render_ctk_icon("file-medical", fill="#CCCCCC", size=14)
        assert icon2 is not None
        assert icon2 is not icon  # se regeneró para el nuevo intérprete Tk
        btn2 = ctk.CTkButton(second, image=icon2, text="+")
        btn2.pack()
        second.update_idletasks()  # no debe lanzar TclError: image "pyimageN" doesn't exist
    finally:
        second.destroy()


def test_icon_cache_uses_weakref_and_stays_stable_within_same_root():
    import weakref

    import customtkinter as ctk

    from core import icon_utils

    root = ctk.CTk()
    root.withdraw()
    try:
        first = icon_utils.render_ctk_icon("folder-plus", fill="#CCCCCC", size=14)
        second = icon_utils.render_ctk_icon("folder-plus", fill="#CCCCCC", size=14)
        assert first is not None and first is second
        ref = icon_utils._CTK_ICON_CACHE.get("__root__")
        assert isinstance(ref, weakref.ref) and ref() is root
    finally:
        root.destroy()

    replacement = ctk.CTk()
    replacement.withdraw()
    try:
        # Al sustituir el root, la caché anterior se descarta aunque el id se reutilice.
        new_icon = icon_utils.render_ctk_icon("folder-plus", fill="#CCCCCC", size=14)
        ref2 = icon_utils._CTK_ICON_CACHE.get("__root__")
        assert isinstance(ref2, weakref.ref) and ref2() is replacement
        assert new_icon is not first
    finally:
        replacement.destroy()


def test_tk_icon_cache_is_scoped_to_active_tk_root():
    import customtkinter as ctk

    from core import icon_utils

    first = ctk.CTk()
    first.withdraw()
    try:
        assert icon_utils.render_tk_icon("folder", fill="#D4A017", size=16) is not None
    finally:
        first.destroy()

    second = ctk.CTk()
    second.withdraw()
    try:
        icon2 = icon_utils.render_tk_icon("folder", fill="#D4A017", size=16)
        assert icon2 is not None
        label = ctk.CTkLabel(second, image=icon2, text="")
        label.pack()
        second.update_idletasks()
    finally:
        second.destroy()
