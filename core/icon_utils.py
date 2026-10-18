"""Safe FontAwesome icon rendering.

Centralizes icon rasterization and guards against zero-size pixmaps, which
crash X11 (bug #1: `X_CreatePixmap` con valor 0x0).
"""
from tkfontawesome import icon_to_image

from logger import logger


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
