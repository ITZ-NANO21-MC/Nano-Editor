"""T-076: dependencia opcional ``opencode-python-sdk`` y registro condicional."""
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

import ai.backend as backend_module
from ai.backend import available_backends, get_backend, unregister_backend

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def _restore_registry():
    factories = backend_module._BACKEND_FACTORIES.copy()
    cache = backend_module._BACKEND_CACHE.copy()
    yield
    backend_module._BACKEND_FACTORIES.clear()
    backend_module._BACKEND_FACTORIES.update(factories)
    backend_module._BACKEND_CACHE.clear()
    backend_module._BACKEND_CACHE.update(cache)


def test_requirements_optional_declares_opencode_python_sdk():
    path = ROOT / "requirements-optional.txt"
    assert path.is_file(), "falta requirements-optional.txt"
    lines = [
        line.strip()
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]
    assert "opencode-python-sdk" in lines


def test_installation_is_documented():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    guide = (ROOT / "Docs/TESTING_GUIDE.md").read_text(encoding="utf-8")
    assert "requirements-optional.txt" in readme
    assert "opencode-python-sdk" in guide


def test_available_backends_includes_sdk_when_installed(_restore_registry, monkeypatch):
    unregister_backend("opencode-sdk")
    monkeypatch.setitem(sys.modules, "opencode", SimpleNamespace(OpencodeServer=object))

    assert backend_module._register_optional_sdk_backend() is True
    assert "opencode-sdk" in available_backends()
    assert get_backend("opencode-sdk").name == "opencode-sdk"


def test_available_backends_excludes_sdk_when_missing(_restore_registry, monkeypatch):
    unregister_backend("opencode-sdk")
    monkeypatch.delitem(sys.modules, "opencode", raising=False)

    def _missing(name):
        raise ImportError(f"No module named '{name}'")

    monkeypatch.setattr(backend_module, "importlib", SimpleNamespace(import_module=_missing))

    assert backend_module._register_optional_sdk_backend() is False
    assert "opencode-sdk" not in available_backends()
    assert {"litellm", "opencode", "opencode-cli"} <= set(available_backends())


def test_available_backends_excludes_foreign_opencode_module(_restore_registry, monkeypatch):
    unregister_backend("opencode-sdk")
    monkeypatch.setitem(sys.modules, "opencode", SimpleNamespace())

    assert backend_module._register_optional_sdk_backend() is False
    assert "opencode-sdk" not in available_backends()
