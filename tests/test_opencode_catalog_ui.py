"""Tests de la ventana del catálogo de OpenCode."""
import os
import time

import pytest

pytestmark = pytest.mark.skipif(
    not os.environ.get("DISPLAY"),
    reason="Requiere un display X11",
)


@pytest.fixture(scope="module")
def ctk_root():
    import customtkinter as ctk

    root = ctk.CTk()
    root.withdraw()
    yield root
    root.destroy()


@pytest.fixture
def catalog_root(tmp_path):
    return tmp_path


def test_catalog_refresh_does_not_block(ctk_root, catalog_root, monkeypatch):
    from ai.opencode_catalog import OpenCodeCatalog
    from ui.opencode_catalog_window import OpenCodeCatalogWindow

    def slow(self):
        time.sleep(0.6)
        self.items = []

    monkeypatch.setattr(OpenCodeCatalog, "refresh", slow)
    win = OpenCodeCatalogWindow(ctk_root, catalog_root)
    start = time.perf_counter()
    win.refresh()
    elapsed = time.perf_counter() - start
    assert elapsed < 0.2, f"refresh bloqueó {elapsed:.2f}s"
    assert "Cargando" in win.status.cget("text")
    win.destroy()
