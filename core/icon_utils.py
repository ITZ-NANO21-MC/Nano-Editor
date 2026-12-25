"""Safe FontAwesome icon rendering.

Centralizes icon rasterization and guards against zero-size pixmaps, which
crash X11 (bug #1: `X_CreatePixmap` con valor 0x0).

Also provides :func:`render_ctk_icon`, which returns a ``CTkImage`` instead of
a raw ``tksvg.SvgImage``: CustomTkinter warns (and does not scale) when a
non-``CTkImage`` is used, and raw SVG images look blurry on HiDPI screens.
"""

import os
import tempfile
import tkinter as tk
import weakref

from PIL import Image, ImageTk
from tkfontawesome import icon_to_image

from logger import logger

_CTK_ICON_CACHE: dict = {}
_TK_ICON_CACHE: dict = {}


def _root_scoped(cache: dict) -> dict:
    """Descarta el caché cuando cambia el intérprete Tk (evita `image "pyimageN" doesn't exist`).

    Se guarda una referencia débil en vez de ``id(root)``: un ``id`` puede
    reutilizarse tras recolectar el root anterior y dejar imágenes de un Tk muerto.
    """
    root = tk._default_root
    ref = cache.get("__root__")
    alive = ref() if isinstance(ref, weakref.ref) else None
    if root is None or alive is not root:
        cache.clear()
        cache["__root__"] = weakref.ref(root) if root is not None else None
    return cache


def render_icon(name: str, fill=None, width: int = 20):
    """Render a FontAwesome icon safely.

    Returns the rendered image, or ``None`` when the icon cannot be rendered
    or would produce a 0x0 pixmap (which crashes X11).
    """
    try:
        img = icon_to_image(name, fill=fill, scale_to_width=width)
    except Exception as e:
        logger.warning(f"Icon '{name}' could not be rendered: {e}")
        return None

    try:
        w, h = int(img.width()), int(img.height())
    except Exception:
        w = h = 0

    if w <= 0 or h <= 0:
        logger.warning(f"Icon '{name}' rendered with invalid size {w}x{h}; skipping")
        return None
    return img


def render_tk_icon(name: str, fill=None, size: int = 16, scale: float = 2.0):
    """Renderiza un icono como ``ImageTk.PhotoImage`` para widgets ``ttk``.

    ``CTkImage`` no es una imagen Tk: no expone un nombre Tcl y ``ttk.Treeview``
    rechaza su representación como cadena. El SVG se rasteriza a ``size * scale``
    y se reduce a ``size`` píxeles para conservar el antialiasing.

    Devuelve ``None`` cuando el icono no puede renderizarse.
    """
    key = (name, fill, size, scale)
    cache = _root_scoped(_TK_ICON_CACHE)
    if key in cache:
        return cache[key]

    pixels = max(1, int(round(size * scale)))
    svg = render_icon(name, fill=fill, width=pixels)
    if svg is None:
        return None

    pil_image = _svg_to_pil(svg)
    if pil_image is None:
        return None

    width = max(1, size)
    height = max(1, int(round(size * pil_image.height / pil_image.width)))
    if pil_image.size != (width, height):
        pil_image = pil_image.resize((width, height), Image.Resampling.LANCZOS)

    try:
        image = ImageTk.PhotoImage(pil_image)
    except Exception as e:
        logger.warning(f"Failed to build PhotoImage for '{name}': {e}")
        return None

    cache[key] = image
    return image


def render_ctk_icon(name: str, fill=None, size: int = 20, scale: float = 2.0):
    """Render a FontAwesome icon as a ``CTkImage`` (HiDPI friendly).

    The icon is rasterized at ``size * scale`` physical pixels and displayed
    at ``size`` logical pixels, so it stays crisp on HiDPI displays and
    CustomTkinter stops warning about non-``CTkImage`` images.

    Returns ``None`` when the icon cannot be rendered; callers should fall
    back to :func:`render_icon`.
    """
    key = (name, fill, size, scale)
    cache = _root_scoped(_CTK_ICON_CACHE)
    if key in cache:
        return cache[key]

    pixels = max(1, int(round(size * scale)))
    try:
        svg = icon_to_image(name, fill=fill, scale_to_width=pixels)
    except Exception as e:
        logger.warning(f"Icon '{name}' could not be rendered: {e}")
        return None

    try:
        w, h = int(svg.width()), int(svg.height())
    except Exception:
        w = h = 0

    if w <= 0 or h <= 0:
        logger.warning(f"Icon '{name}' rendered with invalid size {w}x{h}; skipping")
        return None

    pil_image = _svg_to_pil(svg)
    if pil_image is None:
        return None

    try:
        from customtkinter import CTkImage
    except Exception as e:  # pragma: no cover - CustomTkinter is a hard dep
        logger.warning(f"CTkImage is unavailable: {e}")
        return None

    # Preserve the aspect ratio of the original icon.
    display_height = max(1, int(round(size * h / w)))
    try:
        image = CTkImage(
            light_image=pil_image,
            dark_image=pil_image,
            size=(size, display_height),
        )
    except Exception as e:
        logger.warning(f"Failed to build CTkImage for '{name}': {e}")
        return None

    cache[key] = image
    return image


def _svg_to_pil(svg_image):
    """Convert a Tk SVG image into a PIL RGBA image via a temporary PNG."""
    path = None
    try:
        handle, path = tempfile.mkstemp(prefix="nano_icon_", suffix=".png")
        os.close(handle)
        svg_image.write(path)
        with Image.open(path) as image:
            return image.convert("RGBA")
    except Exception as e:
        logger.warning(f"Failed to rasterize icon: {e}")
        return None
    finally:
        if path and os.path.exists(path):
            try:
                os.unlink(path)
            except OSError:
                pass
