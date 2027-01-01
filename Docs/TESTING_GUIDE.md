# 🧪 Guía de Testing - NanoEditor v4.0

## ✅ Estado Actual de la Suite

- **Total:** **454 tests recopilados en 71 archivos** (`pytest --collect-only -q`, venv `/home/nano/Documentos/dev-env`, 2026-12-12).
- **Recuento actual (2026-12-12):** en este ciclo documental **no se ejecutó la suite completa**; 454 es el número de tests recopilados, no de tests aprobados. En ciclos anteriores se registraron `445 passed + 1 fallo de performance preexistente` (`test_large_file_lexing_budget`, presupuesto de 12 s excedido en entorno lento) y `451 passed + 2 fallos` antes de corregir una expectativa; las suite targetadas quedaron en verde.
- **Histórico con X11:** `400 passed, 32 warnings, 4 errors` verificado por opencode (Xvfb, 2026-12-04, incluye T-057/T-058/T-021…T-025/T-027/T-034/T-035/T-036/T-039/T-042/T-043/T-060/T-061/T-062/T-063/T-018/T-026/T-037/T-038/T-041/T-044/T-045/T-047/T-048/T-049/T-050/T-051/T-052/T-053/T-054/T-055/T-056); los 4 errors son flakiness de `tests/test_ui_smoke.py` por interacción de imágenes Tk entre raíces, no regresiones funcionales. Nano verificó `215 passed` antes de T-057; pendiente re-verificar en su entorno con el total actual.
- **Sin `DISPLAY`:** último conocido: `193 passed, 22 skipped` en `/root/venv_proyecto` y `192 passed, 22 skipped, 1 failed` en `/home/nano/Documentos/dev-env` (fallo intermitente de `tests/test_ai_tools.py::test_terminal_run_async`). Pendiente re-verificación tras T-057.
- **No hay un único entorno de referencia:** cada autor usa su propio venv; reporta siempre cuál utilizó.
- **Cobertura real:** no medida globalmente; usa **Run → Coverage** en la GUI para generar `.nano/coverage.json` y ver las líneas cubiertas. Si `coverage.py` no está instalado, la acción avisa sin romper la app.
- **Historial del runner:** configuración y últimas ejecuciones en `.nano/testing/config.json` y `.nano/testing/history.json`; el selector **Historial** del Test Explorer muestra las 10 más recientes.

## 👥 Entornos por autor

Cada autor ejecuta la suite en su propio entorno; los recuentos sin `DISPLAY` pueden diferir sin que ello indique un fallo del código.

| Autor | Venv | Python | Display | Última verificación |
| :--- | :--- | :--- | :--- | :--- |
| Nano | `/home/nano/Documentos/dev-env` | 3.12 | `DISPLAY=:0.0` / sin display | `215 passed` con X11; `192 passed, 22 skipped, 1 failed` sin display *(antes de T-057; pendiente re-verificar con 454 tests recopilados)* |
| opencode | `/root/venv_proyecto` | 3.14.4 | `xvfb-run -a` / sin display | `400 passed, 4 errors` con Xvfb (2026-12-04, incluye T-057/T-058/T-021…T-025/T-027/T-034/T-035/T-036/T-039/T-042/T-043/T-060/T-061/T-062/T-063/T-018/T-026/T-037/T-038/T-041/T-044/T-045/T-047/T-048/T-049/T-050/T-051/T-052/T-053/T-054/T-055/T-056; 4 errors = flakiness `test_ui_smoke.py`); sin display último conocido `193 passed, 22 skipped` *(pre-T-057)* |

**Regla:** al reportar resultados, indicar autor/venv, versión de Python y modo de display. No mezclar cifras de entornos distintos.

## 🔌 Backend opcional `opencode-sdk` (T-076)

`opencode-python-sdk` es una dependencia **opcional** declarada en `requirements-optional.txt`:

```bash
pip install -r requirements-optional.txt
```

Sin instalarla, `ai.backend.available_backends()` devuelve `['litellm', 'opencode', 'opencode-cli']` y la cadena de fallback sigue siendo `ACP → opencode-cli → LiteLLM`. Tras instalarla, `ai.backend` registra automáticamente `opencode-sdk` y `available_backends()` lo incluye:

```bash
python3 -c "from ai.backend import available_backends; print(available_backends())"
```

Los tests de `tests/test_optional_sdk_requirement.py` validan ambos casos sin exigir que el paquete esté instalado en el entorno de pruebas.

## 🔌 Conexión automática MCP con OpenCode (T-075)

`tests/test_mcp_autoconnect.py` cubre la inyección de `mcp.servers.nanoeditor` vía `OPENCODE_CONFIG_CONTENT` (`AISessionPanel` y factory CLI), el envío de `mcpServers` en `session/new` de ACP y el flujo de aprobación ✅/❌ del servidor MCP (denegación por defecto, ejecución tras aprobación). Con `DISPLAY` activo se ejecuta además el test del panel; sin display se omite (`1 skipped`).

## 💬 Panel unificado «IA Chat» (T-104)

`tests/test_ai_chat_unified.py` valida la vista única sin `CTkTabview`, el selector de hasta 4 backends (`litellm`, `opencode`, `opencode-cli`, `opencode-sdk` si está instalado), el pin del backend frente a `AI_BACKEND_CHANGED`, el filtro de bloques `<thinking>` de ACP, el contexto implícito, el botón explícito de *Modo proyecto* y el puente con el Nano-Agent (prompt + resumen + `.nano/chat/last_chat_context.md`). Requiere `DISPLAY` (verificado con `Xvfb` directo); 86 passed en regresión dirigida junto a panel/layout/backend.

## 🧩 Visor ACP y slash commands (T-106)

`tests/test_tui_adapters.py` verifica el registro `TuiAdapter` (`opencode-acp`, `opencode-cli`, stub `agy`, capacidades y `CliSpec`, aislamiento de `session_key`). `tests/test_command_registry.py` cubre carga de `.md` con frontmatter `description`, precedencia proyecto > global > ACP, expansión de `$ARGUMENTS`/`$1` y autocompletado. `tests/test_ai_session_panel.py` comprueba las tarjetas plegables de pensamiento/tool/permiso (✅/❌) y el autocompletado `/` + `<Tab>`; `tests/test_opencode_backend.py` verifica el reenvío enriquecido de `tool_call`/`permission_request`. Verificación dirigida: **108 passed** bajo Xvfb directo; smoke de `App()` bajo Xvfb sin errores.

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

**Actualizado:** 2026-12-03
**Responsable:** Nano-Agent AI
