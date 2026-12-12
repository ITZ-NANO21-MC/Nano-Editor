# PATTERNS - NanoEditor

> Guía de implementación y patrones del proyecto. Todo código nuevo debe respetar estas reglas.
> Última actualización: 2026-12-01

## 🧱 Capas y Responsabilidades

| Capa | Directorio | Responsabilidad |
| :--- | :--- | :--- |
| Motor (Core) | `core/` | Lógica de edición, archivos, tabs, highlight, git, debugger, refactoring |
| IA | `ai/` | Cliente LiteLLM, agente, assistants, tools, seguridad, ghost text |
| GUI | `ui/` | Widgets, paneles, diálogos, menús (sin lógica de negocio pesada) |
| Terminal | `terminal/` | Interfaz y gestión de procesos shell |
| Navegación | `navigation/` | Goto definition, búsqueda, contexto de proyecto |
| Plugins | `plugins/` | API de extensiones, manager, hot-reload e importador de temas |

**Regla de oro:** la UI no debe contener lógica de negocio; el core no debe importar de `ui/`.

## 📡 Comunicación entre Componentes

- Usar **`event_bus.py`** (pub/sub) para desacoplar componentes:
  ```python
  event_bus.subscribe("file.opened", on_file_opened)
  event_bus.publish("file.opened", {"path": path})
  ```
- Evitar dependencias circulares; los imports deben ser absolutos por paquete.

## 🎨 Estilo de Código

- Identificadores y nombres en **inglés**; comentarios y textos de usuario en **español**.
- Usar documentstrings estilo Google en clases y métodos públicos.
- Tipado donde aplique; funciones pequeñas y de responsabilidad única (SOLID).
- No añadir comentarios redundantes.

## 🗂️ Acceso a Datos / Disco

- Todas las operaciones de archivo pasan por `core/file_handler.py`.
- Límite de tamaño: 10MB. Crear backups `.bak` antes de sobrescribir.
- Estado en runtime se persiste en `.nano/` (`session.json`, `tasks.json`, `plugins.json`).

## 🛡️ Seguridad

- Sanitizar comandos con `shlex`.
- Operaciones de terminal/agente deben pasar por `ai/security.py` (Human-in-the-loop).
- Nunca loguear ni versionar secretos; usar `config.py` / `.env`.

## 🤖 Integración IA

- Toda llamada a modelos pasa por `ai/client.py` (abstracción LiteLLM).
- Prompts centralizados en `ai/prompts.py`; no incrustar prompts en la UI.
- **Enrutamiento (ADR-006):** el Nano-Agent usa el cliente primario (`AI_BACKEND`); las funciones de texto (Explain/Fix/Docstring/Translate/Optimize, autocompletado, snippets) usan el cliente de asistencia derivado. Con OpenCode, ese cliente es `opencode-cli` con `OPENCODE_MODEL`; con LiteLLM, es el propio LiteLLM.
- El bundle SDD se inyecta solo con LiteLLM; con OpenCode se usa su catálogo de skills/comandos/agents (nunca ambos).
- Las tools de NanoEditor se exponen a OpenCode mediante MCP local; las tools mutantes requieren aprobación por `EventBus`.
- Los comandos del agente son plantillas `.md` con frontmatter y `$ARGUMENTS`; se descubren en directorios del workspace/global, no se hardcodean.
- Streaming en tiempo real para respuestas de chat.
- **Política T-H107 (aprobada):** enviar a modelos externos sólo el contexto mínimo necesario (fragmento/fichero relevante) y nunca secretos ni `.env`. Los prompts nuevos (CoT, generación de snippets y code review) deben revisarse y aprobarse antes de implementarse (T-026, T-041, T-047).

## 🧪 Pruebas

- Framework: **pytest**. Ubicación: `tests/` (un archivo por módulo: `test_<modulo>.py`).
- Todo módulo nuevo requiere pruebas unitarias; usar mocks (`pytest-mock`) para IA/red/terminal.
- Meta de cobertura: Unit ≥ 80%.
- Ejecutar con `./scripts/run_tests.sh` o `pytest`.
- Cada autor usa su propio venv; al reportar resultados indicar siempre venv, versión de Python y modo de display. Los recuentos pueden diferir entre entornos: detalle en `Docs/TESTING_GUIDE.md`.

## 🧹 Linting y Calidad de Código

- **Linter/Formatter:** [Ruff](https://docs.astral.sh/ruff/) — configuración en `pyproject.toml`.
- Ejecutar antes de commitear:
  ```bash
  ruff check .        # análisis
  ruff format .       # formateo
  ```
- Reglas activas: `E`/`W` (pycodestyle), `F` (pyflakes), `I` (imports), `N` (naming), `UP` (pyupgrade), `B` (bugbear), `C4` (comprehensions).
- Longitud de línea: 100. Target: Python 3.11.
- Excluye `.context/`, `legacy/` y `env/`.
- No añadir `# noqa` sin justificación.

## 📦 ML (si aplica)


No aplica actualmente: NanoEditor no entrena modelos; consume LLMs vía LiteLLM.
