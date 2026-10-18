# Tests - NanoEditor v4.0

## 📋 Test Suite

Suite de pruebas unitarias e integración (headless, sin GUI ni API keys reales) para NanoEditor v4.0.

- **15 archivos** de test con **124 funciones** `test_*`.
- Framework: **pytest** (con fallback a `unittest` en `scripts/run_tests.sh`).

## 🧪 Tests Incluidos

| Archivo | Cubre |
|---|---|
| `test_ai.py` | Imports del paquete `ai/`, `ToolRegistry`, seguridad y prompts de IA |
| `test_ai_tools.py` | `ai/tools.py` (`ToolRegistry`) con workspace temporal (pytest) |
| `test_config.py` | Carga de `.env`, valores por defecto y conversión de tipos |
| `test_core.py` | Imports del paquete `core/` |
| `test_debugger.py` | `BreakpointManager` (depurador) |
| `test_gemini_client.py` | Cliente de IA: streaming y manejo de errores (mocks) |
| `test_git.py` | `GitManager` |
| `test_navigation.py` | Imports de `navigation/`, `ProjectContext` y `GotoDefinition` |
| `test_refactoring.py` | Herramientas de refactor (Renamer/Extractor) |
| `test_session.py` | `SessionManager` |
| `test_tab_manager.py` | `EditorTab` y gestión de pestañas |
| `test_terminal.py` | Imports de `terminal/` y paneles |
| `test_ui.py` | Imports del paquete `ui/` |
| `test_utils.py` | Utilidades de archivo y rutas |
| `test_workspace.py` | `WorkspaceManager` y `TaskRunner` (pytest) |

## 🚀 Ejecutar Tests

### Opción 1: Script (Recomendado)
```bash
./scripts/run_tests.sh
```

### Opción 2: Directo
```bash
python3 -m pytest tests/ -v
# o
python3 -m unittest discover -s tests -p "test_*.py" -v
```

### Opción 3: Cobertura
```bash
coverage run -m pytest tests/
coverage report
```

## 📊 Cobertura

La cobertura no se ha medido recientemente. Ejecuta `coverage` (arriba) para obtener el reporte actual.

## 🎯 Próximos Tests

- [ ] Tests de integración para la GUI
- [ ] Tests para `ai/file_operations.py`
- [ ] Tests para el resaltado de sintaxis asíncrono
- [ ] Elevar la cobertura hacia el 70%
- [x] Mocks de la API de IA (LiteLLM/Gemini)

## 📝 Notas de Robustez

- **Aislamiento de UI**: módulos como `tab_manager.py` y `text_area.py` se importan sin `customtkinter`, permitiendo tests headless.
- **Ejecución Headless**: no requiere ventana gráfica ni API key real.
- **Velocidad**: la suite completa se ejecuta en pocos segundos (≈3.6 s).

## 🔧 Agregar Nuevos Tests

1. Crear `tests/test_<nombre>.py`
2. Escribir funciones `test_*` (pytest) o clases `unittest.TestCase`
3. Ejecutar con `./scripts/run_tests.sh`

Ejemplo (pytest):
```python
def test_suma():
    assert 1 + 1 == 2
```

Ejemplo (unittest):
```python
import unittest

class TestMiModulo(unittest.TestCase):
    def test_algo(self):
        self.assertEqual(1 + 1, 2)

if __name__ == "__main__":
    unittest.main()
```