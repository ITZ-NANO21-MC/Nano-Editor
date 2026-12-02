# 🧪 Guía de Testing - NanoEditor v4.0

## ✅ Estado Actual de la Suite

- **Total:** 215 tests en 21 archivos.
- **Con X11 virtual:** `215 passed` (`xvfb-run -a python -m pytest -q`).
- **Sin `DISPLAY`:** `192 passed, 22 skipped, 1 failed` (los tests de UI se saltan, incluido el nuevo test de regresión del DebugPanel). El fallo es `tests/test_ai_tools.py::test_terminal_run_async`, intermitente: pasa al ejecutarlo aislado y en la suite con X11.
- **Entorno de referencia:** venv `/root/venv_proyecto`, Python 3.14.4.
- **Cobertura real:** no medida globalmente; usa **Run → Coverage** en la GUI para generar `.nano/coverage.json` y ver las líneas cubiertas. Si `coverage.py` no está instalado, la acción avisa sin romper la app.

---

## 🏗️ Distribución de Tests por Módulo

| Ámbito | Archivos representativos | Qué cubre |
| :--- | :--- | :--- |
| Core editor | `test_core.py`, `test_tab_manager.py`, `test_file_handler.py` | Importaciones, pestañas, ficheros y operaciones seguras |
| AI y agente | `test_ai.py`, `test_agent.py`, `test_gemini_client.py` | Tools, seguridad, prompts y mocks de LiteLLM |
| UI y paneles | `test_ui.py`, `test_ui_smoke.py` | Importación de paneles, iconos y arranque bajo X11 |
| Navegación | `test_navigation.py` | Goto definition, contexto y búsqueda de proyecto |
| Terminal | `test_terminal.py`, `test_session.py` | Ciclo de vida del proceso y sesión headless |
| Runner de tests | `test_test_runner.py`, `test_coverage.py` | Descubrimiento, ejecución, resultados y cobertura |
| Plugins | `test_plugins.py` | API, ciclo de vida, dependencias, hot-reload y temas |

---

## 🚀 Cómo Ejecutar los Tests

```bash
# Con X11 virtual (incluye los tests de UI)
xvfb-run -a python -m pytest -q -p no:cacheprovider

# Sin display (los tests de UI se saltan)
env -u DISPLAY python -m pytest -q -p no:cacheprovider

# Un módulo concreto
python -m pytest tests/test_plugins.py -v
```

---

## 🧪 Test Explorer y cobertura desde la GUI

- **Test Explorer:** icono de matraz o `Run → Test Explorer`.
  - `Refrescar` vuelve a descubrir tests.
  - `Run all` / `Run selected` / `Stop` ejecutan o cancelan en un hilo de fondo.
  - Los resultados llegan en vivo vía `TestRunner.add_listener` y se colorean por estado.
- **Cobertura:** `Run → Coverage` genera el informe JSON y resalta el fichero abierto con `covered`/`uncovered`.

---

## 🧪 Regresiones recientes

- **Bug #7 (DebugPanel):** `tests/test_debug_panel_ui.py::test_raw_tk_bindings_are_not_broken_by_a_custom_substitute` comprueba que los `bind` internos de Tkinter siguen funcionando en el panel (requiere `DISPLAY`; se salta automáticamente sin él).

---

## 🛠️ Herramientas Utilizadas

- **Pytest:** motor principal.
- **pytest-mock / unittest.mock:** mocks de APIs externas y de UI.
- **Xvfb:** X11 virtual para los tests de arranque de la interfaz.
- **coverage.py:** generación del informe de cobertura (opcional en el entorno de desarrollo).

---

## 🎯 Plan de Testing Futuro

1. **T-034:** tests de performance (arranque, highlight y ficheros grandes).
2. **T-035:** persistencia del histórico de ejecuciones y configuración del runner.
3. **CI/CD:** GitHub Actions para ejecutar la suite en cada push.

---

**Actualizado:** 2026-12-02
**Responsable:** Nano-Agent AI
