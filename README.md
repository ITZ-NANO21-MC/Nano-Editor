# NanoEditor v4.0 (Modular Edition)

[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Status](https://img.shields.io/badge/Status-Production%20Ready-success.svg)]()

Editor de código moderno y ligero con interfaz estilo VS Code, integración completa de IA con chat en tiempo real y arquitectura robusta. Diseñado para ser rápido, seguro y fácil de extender.

**Puntuación de Calidad: 9.0/10** ⭐⭐⭐⭐⭐

## ✨ Características Principales

### 🎨 Interfaz Profesional
- **Estilo VS Code**: Sidebar con iconos, explorador de archivos, paneles laterales
- **Multi-tab**: Gestión de múltiples archivos con pestañas
- **Temas Light/Dark**: Cambio dinámico con colores optimizados
- **Feedback Visual**: Notificaciones no intrusivas (success/error/warning/info)
- **Progress Indicators**: Spinners para operaciones largas

### 💻 Editor Avanzado
- **Syntax Highlighting Asíncrono**: 0ms lag, no bloquea la UI
- **Autocompletado Inteligente**: Jedi para Python, snippets por lenguaje y sugerencias IA/ghost text; activación con `Ctrl+Space`, `Ctrl+Shift+Space` y pausa de 1,5 s (proveedores por capas en curso)
- **Goto Definition (F12)**: Navegación de código
- **Find & Replace**: Búsqueda y reemplazo en archivo
- **Project Search**: Búsqueda en todo el proyecto
- **Line Numbers**: Números de línea sincronizados

### 🤖 IA de Última Generación (v3.9)
- **Streaming en Tiempo Real**: Respuestas instantáneas palabra por palabra, sin esperas ("pantallas congeladas").
- **Contexto de Proyecto Dinámico**: La IA analiza automáticamente la estructura de archivos y lee configuraciones clave. Se sincroniza automáticamente con la carpeta abierta en el explorador de archivos.
- **Salida de IA Limpia**: Sistema de prompts ultra-estrictos y post-procesamiento para eliminar Markdown (`**`, backticks, `###`) y JSON no deseado.
- **Autocompletado Ghost Text Pro**: Corregido error de duplicación de código mediante detección de solapamiento y prompts de continuación.
- **Optimize Code 2.0**: Ahora devuelve el código completo optimizado con comentarios inline en lugar de simples sugerencias de texto.
- **Multi-Model Support**: Selección dinámica de 13 modelos Gemini y compatibilidad con OpenAI, Anthropic, DeepSeek y Groq (vía LiteLLM).
- **Metodología SDD para el agente**: bundle `.opencode/` copiable y editable en `<workspace>/.nano/opencode/`; incluye 9 skills (SDD, flujo, dependencias, seguridad, plantillas, tests, revisión), 8 comandos (`plan`, `status`, `test`, `review`, `verify`, `deliver`, `flujo`, `manual`) y 2 agentes (`sdd-agent`, `delivery-guard`), con verificación express por riesgo.
- **Panel de Progreso Agéntico**: hitos por paso, barra de avance y trazas `<thinking>` en streaming en el Agent Panel.
- **Visor de Artefactos**: `implementation_plan.md` y `walkthrough.md` en `.nano/artifacts/`, con apertura en el editor y refresco automático.
- **Code Review automático**: tool `code_review` con fragmento mínimo, secretos redactados y aviso en el Agent Panel.
- **Backends de IA intercambiables**: contrato `Backend`, LiteLLM por defecto y factory lazy controlada por `AI_BACKEND`.
- **OpenCode opcional vía ACP**: `opencode acp` con JSON-RPC por líneas, sesiones con `cwd` absoluto y permisos respondidos por NanoEditor; selección desde Configuración de IA con fallback a LiteLLM.
- **Catálogo OpenCode**: skills/comandos de `~/.config/opencode/` y `.opencode/`, selección manual desde el Agent Panel, recarga automática y auto-inyección de 1-2 skills con aviso.
- **Serialización ACP**: cola local por `sessionId` para prompts concurrentes, sin cola global.
- **Catálogo de modelos**: listado local de LiteLLM y refresco en vivo por proveedor (incluye `GROQ_API_KEY`), con fallback local; con OpenCode se listan sus proveedores/modelos reales vía CLI y los modelos de OpenCode Console con la cuenta personal del usuario (agrupados por familia, conservando los IDs `opencode/<modelo>`).
- **Errores de OpenCode CLI visibles**: si el subproceso falla se muestra `OpenCode CLI terminó con código 1: …` y se reinicia la sesión rota, sin dejar al usuario sin diagnóstico.
- **Settings UI Refactor**: Ventanas de configuración categorizadas.
- **Persistencia con .env**: Configuración guardada automáticamente.
- **10+ Funciones de IA**: Explain, Generate, Refactor, Fix, Optimize, Docstring, Translate, etc.

### 🖥️ Terminal Panel Pro
- **Terminal Interactivo**: Soporte completo para scripts con `input()`.
- **Salida Estable**: Procesamiento por lotes (batching) para evitar corrupción de texto.
- **Colores ANSI**: Soporte para colores profesionales.
- **Autocompletado Pro**: Tabulación inteligente para rutas.
- **Ejecución Integrada**: Botón "Run" sincronizado.

### 🔒 Seguridad Robusta
- Validación completa de inputs
- Sanitización de comandos con `shlex`
- Límites de tamaño de archivo (10MB)
- Backups automáticos (.bak)
- Excepciones específicas
- Sistema de logging completo

## 🚀 Instalación Rápida

### Requisitos
- Python 3.11+
- Linux/macOS/Windows

### Setup Automático

```bash
# 1. Clonar repositorio
git clone https://github.com/ITZ-NANO21-MC/Nano-Editor.git
cd Nano_Editor

# 2. Ejecutar script de setup
./scripts/setup_env.sh

# 3. Configurar API key de Gemini (opcional)
./scripts/configure_apikey.sh

# 4. Ejecutar
./scripts/run.sh
```

### Setup Manual

```bash
# 1. Crear entorno virtual
python3 -m venv env

# 2. Activar entorno
source env/bin/activate  # Linux/macOS
# o
env\Scripts\activate  # Windows

# 3. Instalar dependencias
pip install -r requirements.txt

# 3b. Opcional: habilitar el backend "opencode-sdk"
#     Sin este paquete el editor funciona igual (ACP -> opencode-cli -> LiteLLM).
pip install -r requirements-optional.txt

# 4. Configurar .env (opcional)
cp .env.example .env
# Editar .env con tu GEMINI_API_KEY

# 5. Ejecutar
python3 main.py
```

## 📖 Uso

### Atajos de Teclado

| Atajo | Acción |
|-------|--------|
| `Ctrl+N` | Nueva pestaña |
| `Ctrl+O` | Abrir archivo |
| `Ctrl+S` | Guardar archivo |
| `Ctrl+W` | Cerrar pestaña |
| `Ctrl+F` | Buscar y reemplazar |
| `Ctrl+Shift+F` | Buscar en proyecto |
| `F12` | Goto Definition |
| `Ctrl+Space` | Autocompletado |
| `Ctrl+Shift+Space` | Sugerencias de snippets |
| `Ctrl+Shift+E` | Explorador |
| `Ctrl+Shift+A` | Panel IA |

### Snippets

- Escribe un prefijo y pulsa **`Ctrl+Shift+Space`** para ver las sugerencias; navega con ↑/↓, inserta con **Enter** o **Tab** y cierra con **Esc** (el popup ya no requiere clic derecho).
- Los placeholders se recorren con **Tab** y se limpian con **Esc**.
- Hay 40 snippets integrados en 10 lenguajes (C, C++, CSS, Go, HTML, Java, JavaScript, Python, Rust y TypeScript).
- **Extensions → Importar snippets** abre un diálogo para importar un `code-snippets` de VSCode (JSON/JSONC). Los snippets importados y los generados por IA se guardan en `.nano/snippets/<lenguaje>.json` y se cargan al arrancar.
- **View → Settings...** abre la configuración sin necesidad de recordar `Ctrl+,`.

### Catálogos y paneles

- **Configuración de IA** muestra proveedores y modelos de LiteLLM; si el backend es `opencode`, lista los proveedores/modelos desde `opencode models` en segundo plano y desactiva el campo de API key (OpenCode usa su propia autenticación). La selección se guarda en `.env`, aunque el backend ACP todavía no envía el modelo en `session/new`/`session/prompt`.
- **Settings → Apariencia** tiene scroll, así que el selector de fuente y estilo se alcanzan aunque la ventana sea pequeña.
- **Nano-Agent → 📚 (catálogo OpenCode)** carga los skills/comandos/agents en un hilo de fondo y muestra «Cargando catálogo…»; la interfaz no se congela con catálogos grandes.

### Enrutamiento de IA (ADR-006)

- En **Configuración de IA** hay un bloque **«Backends por función»**: `AGENT_BACKEND`, `ASSISTANT_BACKEND`, `TERMINAL_BACKEND`, `AUTOCOMPLETE_BACKEND` y `SNIPPET_BACKEND`. Cada uno puede dejarse en *(global)* para usar `AI_BACKEND`.
- El **Nano-Agent** usa el backend seleccionado (`litellm` u `opencode`) con su metodología: bundle SDD de NanoEditor con LiteLLM; skills/comandos/agents propios de OpenCode con OpenCode.
- **Explain/Fix/Docstring/Translate/Optimize**, el autocompletado y el generador de snippets usan un cliente de asistencia derivado: con LiteLLM, sus modelos; con OpenCode, el proveedor/modelo elegido en el desplegable, ejecutado por `opencode run --format json --model <modelo>` en segundo plano.
- Cadena de fallback de OpenCode: **ACP → CLI (`opencode-cli`) → SDK opcional (`opencode-python-sdk`) → LiteLLM**. El SDK solo se registra si está instalado.
- El desplegable de OpenCode muestra todos los modelos de la CLI y de OpenCode Console, agrupados por familia (Anthropic, OpenAI, Google, Qwen, DeepSeek, opencode, …); los IDs reales `opencode/<modelo>` se conservan internamente. El catálogo de LiteLLM se guarda en `.nano/model_catalog.json` al pulsar **🔄**.
- Las tools de NanoEditor se exponen a OpenCode mediante un servidor MCP local (`ai/nano_mcp_server.py`), con aprobación ✅/❌ para las mutantes (denegadas por defecto si no hay callback). **T-075:** `ai/nano_mcp_config.py` inyecta `mcp.servers.nanoeditor` vía `OPENCODE_CONFIG_CONTENT` en `AISessionPanel`/CLI y envía `mcpServers` en `session/new` de ACP, conservando los servidores MCP ya configurados.
- El panel inferior es un **panel unificado «IA Chat»** (T-104): selector de backend entre `LiteLLM`, `OpenCode ACP`, `OpenCode CLI` y `OpenCode SDK` (este último solo si `opencode-python-sdk` está instalado), con etiquetas honestas (sin «Gemini»), contexto del proyecto incluido por defecto y botón explícito **«🏗️ Modo proyecto»** para generar estructura de archivos. Incluye el puente con el Nano-Agent: **«Delegar al agente»** envía el prompt más un resumen del chat y la transcripción completa en `.nano/chat/last_chat_context.md` (activable/desactivable con «Contexto del chat»), y **«Ver en chat»** vuelve a mostrar el panel. `AgentPanel` no se modifica.

- **Visor de eventos ACP y slash commands (T-106):** el panel muestra tarjetas plegables de pensamiento, llamadas a tools (archivo/comando/resultado), peticiones de permiso (✅/❌ según la decisión del backend) y eventos ACP; la ejecución y la aprobación siguen en el backend. `ai/tui_adapters.py` registra `opencode-acp`, `opencode-cli` y un stub `agy` con capacidades y `CliSpec`, y `core/command_registry.py` carga comandos de `.opencode/commands/*.md` y `~/.config/opencode/commands/*.md` con `$ARGUMENTS`/`$1` y precedencia proyecto > global > ACP, con autocompletado `/` y `<Tab>` en el input.
- Los comandos del agente se invocan como `/nombre [argumentos]` y se descubren desde `~/.config/opencode/commands/`, `.opencode/commands/`, `.nano/opencode/commands/` y `.nano/commands/` (o `OPENCODE_COMMANDS_PATH`). Sustituyen `$ARGUMENTS` y pueden fijar `agent`/`model` en el frontmatter. En **Settings → Metodología del agente** hay un botón **Nuevo comando**.

### Funciones de IA

1. Selecciona código o haz una pregunta en el chat.
2. Para el chat, puedes marcar la casilla **"Incluir Contexto del Proyecto"** para que la IA entienda tu entorno de trabajo.
3. Menú **AI Assistant** → Elige función.
4. **Streaming**: Verás la respuesta generarse en tiempo real.
5. Inserta o revisa el código generado.

### Terminal

- **Mostrar/Ocultar**: Menú View → Toggle Terminal
- **Ejecutar archivo**: Menú Run → Run in Terminal
- **Comandos**: Escribe directamente en el terminal

### Plugins

Para instalar un plugin, copia un fichero `.py` en `.nano/plugins/` del workspace abierto (todavía no hay marketplace):

```python
from plugins.plugin_api import Plugin, PluginMetadata

class HolaPlugin(Plugin):
    metadata = PluginMetadata(name="hola", description="Saluda desde el editor")

    def activate(self):
        self.context.event_bus.emit("plugin_saludo", "hola")

    def commands(self):
        return {"hola.saludar": lambda: print("¡Hola!")}
```

- Panel **Extensions** (icono `boxes`): lista, **Activar/Desactivar**, **Detalles** y **Recargar**.
- Menú **Plugins**: comandos aportados por los plugins activos.
- El estado se guarda en `.nano/plugins.json` y los cambios en los ficheros se detectan cada 2 s.
- **Sin sandbox todavía**: los plugins son código Python de confianza; T-018 implementará acceso de sólo lectura, sin subprocess ni red.
- Ejemplo local verificado (`hola-test`, comando en el menú Plugins + hot-reload) y su prueba paso a paso en `Docs/Guia_Plugins.md`.

### Test Explorer y cobertura

- Icono de matraz o **Run → Test Explorer**: descubre tests de pytest en `<workspace>/tests`.
- Botones **Refrescar**, **Run all**, **Run selected** y **Stop**, con resultados en vivo por color.
- **Run → Coverage** genera `.nano/coverage.json` y resalta las líneas cubiertas/no cubiertas del fichero abierto (requiere `coverage.py`).

### Temas de VSCode

En **Extensions → Tema** se elige un `.json` de tema de VSCode. Se leen `editor.background`, `editor.foreground`, `editorCursor.foreground`, `sideBar.background` y `statusBar.background`; se aplican en caliente el fondo, texto y cursor del editor y la barra de estado. El cambio no se persiste al reiniciar y no incluye token colors. Hay un tema de ejemplo verificado (`Nano Demo`) y su JSON en `Docs/Guia_Plugins.md`.

## 📊 Estado del Proyecto

### ✅ Completado (100%)

- [x] Editor multi-tab funcional
- [x] Syntax highlighting asíncrono
- [x] Terminal integrado
- [x] IA Assistant (10+ funciones)
- [x] **Chat con Streaming en tiempo real**
- [x] **IA con Contexto de Proyecto (FileSystem Awareness)**
- [x] Temas Light/Dark
- [x] Feedback visual
- [x] Sistema de logging
- [x] Validación de inputs
- [x] Sanitización de comandos
- [x] **Suite de Tests Robusta (454 tests recopilados en 71 archivos; entornos por autor en `Docs/TESTING_GUIDE.md`)**
- [x] **Sistema de plugins** (API, manager, hot-reload y temas VSCode)
- [x] **Test Explorer y cobertura**
- [x] **Robustez de módulos (importación sin UI)**
- [x] Type hints
- [x] Event Bus (bajo acoplamiento)

### 🔄 Próximas Mejoras (estado 2026-12-12)

Cadena **P0, secuencial desbloqueante** — no se inicia la tarea N+1 hasta que la N pase tests y esté commiteada (detalle en `Docs/plans/2026-12-12-priority-sequence.md`):

```
T-099 → T-094 → T-095 → T-102 → T-100 → T-091 → T-093 → T-096 → T-092 → T-098 → T-076 → T-075 → T-104 → T-106
```

| Bloque | Tareas | Contenido |
| :--- | :--- | :--- |
| P0 (14) | T-099, T-094, T-095, T-102, T-100, T-091, T-093, T-096, T-092, T-098, T-076, T-075, T-104, T-106 | Reemplazo de prefijo (`claclass`), atajos, hilo de autocompletado, filtrado estilo VS Code, keywords por lenguaje, Test Explorer, recarga externa, layout, file tree, sesión, SDK opcional, MCP automático, panel «IA Chat» y visor de eventos ACP/slash commands |
| P1 (4) | T-087 … T-090 | Catálogos JSON de i18n, traducción en caliente y respuestas de IA en español |
| P2 (2) | T-101, T-046 | Adaptador LSP y caché de respuestas |

Tras estas cadenas viene la **Fase 4** (colaboración, CI/CD, seguridad, performance, UI/UX y release v4.0). Los bugs conocidos están en `.context/STATE.md` y `Docs/bug_errores_refactorizacion.md`.

## 📁 Estructura del Proyecto

```
Nano-Editor/
├── main.py                    # Punto de entrada principal (v4.0)
├── core/                      # Componentes principales del editor
│   ├── editor_view.py         # Aplicación principal (App)
│   ├── text_area.py           # Editor de texto base
│   ├── tab_manager.py         # Gestión de pestañas y archivos abiertos
│   ├── workspace/             # Workspaces
│   └── tasks/                 # Ejecución de tareas
├── ui/                        # Interfaz gráfica y paneles
│   ├── sidebar.py             # Barra lateral y explorador
│   ├── menu_bar.py            # Barra de menú superior
│   └── status_bar.py          # Barra de estado inferior
├── ai/                        # Integración de IA y Agente
│   ├── assistant.py           # Orquestador del asistente IA
│   ├── agent.py               # Agente autónomo con tools
│   └── client.py              # Cliente LiteLLM multimodelo
├── navigation/                # Navegación de código y búsqueda
│   ├── goto_definition.py     # Lógica F12 (Goto Definition)
│   └── project_context.py     # Análisis de contexto de proyecto
├── terminal/                  # Consola interactiva integrada
│   └── panel.py               # UI y proceso de la terminal
├── tests/                     # Suite de pruebas (71 archivos, 454 tests recopilados)
├── plugins/                   # API y manager de extensiones
├── Docs/                      # Documentación y guías
├── scripts/                   # Scripts de utilidad (run.sh, run_tests.sh, ...)
├── legacy/                    # Snapshots archivados v1/v2 (sin mantenimiento)
├── .context/                  # Documentación SDD (CONTEXT, ROADMAP, STATE, ...)
└── .prompts/                  # Prompts de roles IA
```

## 🧪 Testing

```bash
# Ejecutar todos los tests (headless)
./scripts/run_tests.sh

# Ejecutar tests con reporte de cobertura
coverage run -m unittest discover -s tests -p 'test_*.py'
coverage report
```

## 📚 Documentación

- **Contexto SDD** en `.context/`: `CONTEXT.md`, `ROADMAP.md`, `STATE.md`, `DECISIONS.md`, `PATTERNS.md`, `WORKFLOW.md`.
- **Guías** en `Docs/`:
  - `Guia_Editor_Core.md`, `Guia_Terminal.md`, `Guia_IA_Agent.md`, `Guia_Workspace.md`
  - `Guia_Plugins.md`, `Guia_Refactoring.md`, `Guia_Git.md`, `Guia_Debugging.md`
  - `Guia_Colaboracion_Testing.md`, `TESTING_GUIDE.md`
  - `Lista_Tools_Funcionalidades_Agente.md` (catálogo de tools del agente)
  - `Estrategia_Optimizacion_Futura.md`
  - `bug_errores_refactorizacion.md` (bugs conocidos)
- **Diseños** en `Docs/specs/`: arquitectura de backends (ADR-006), preferencia de idioma, UX del editor y proveedores de autocompletado.
- **Planes de ejecución** en `Docs/plans/`: enrutamiento de IA, GUI/snippets, i18n, UX, autocompletado y `2026-12-12-priority-sequence.md` (cadena P0).

## 🔧 Configuración

### Variables de Entorno (.env)

```bash
GEMINI_API_KEY=your-api-key-here
AI_MODEL=gemini/gemini-2.5-flash
AI_TIMEOUT=60
```

### Logs

Logs guardados en: `~/.nanoeditor/logs/nanoeditor.log`

```bash
# Ver logs en tiempo real
tail -f ~/.nanoeditor/logs/nanoeditor.log

# Buscar errores
grep ERROR ~/.nanoeditor/logs/nanoeditor.log
```

## 🤝 Contribuir

1. Fork el proyecto
2. Crea una rama (`git checkout -b feature/AmazingFeature`)
3. Commit cambios (`git commit -m 'Add AmazingFeature'`)
4. Push a la rama (`git push origin feature/AmazingFeature`)
5. Abre un Pull Request

## 📝 Changelog

### Documentación (Diciembre 2026)
- ✅ **Estado actual sincronizado (2026-12-12):** README, `.context/STATE.md`, `.context/ROADMAP.md`, `.context/DECISIONS.md` y `Docs/TESTING_GUIDE.md` reflejan ADR-006 implementada, 92 tareas (71 hechas, 2 descartadas, 19 pendientes), la cadena P0 y 454 tests recopilados. Nuevos diseños y planes de i18n, UX y autocompletado indexados en `Docs/specs/` y `Docs/plans/`.
- ✅ **Ejemplos locales verificados:** plugin `hola-test` (comando en el menú Plugins, activar/desactivar y hot-reload) y tema `Nano Demo` (importación desde Extensions → Tema). Código, pasos de prueba y resultados en `Docs/Guia_Plugins.md`; los ficheros de ejemplo viven en `.nano/` y no se versionan.

### v4.0.2 (Fix del DebugPanel) - Diciembre 2026
- ✅ **Bug #7 corregido:** `_substitute` en `ui/debug_panel.py` sobrescribía `tkinter.Misc._substitute` y provocaba `TypeError` en cada `bind` del panel. Renombrado a `_resolve_config_value`; añadido test de regresión (detalle en `Docs/bug_errores_refactorizacion.md`).

### v4.0.1 (Mantenimiento de repositorio) - Octubre 2026
- ✅ **Consolidación de documentación**: `Informacion/` renombrada a `Docs/`; eliminados 26 documentos históricos.
- ✅ **Depuración de documentación obsoleta**: retirados los documentos de comparativa, roadmap de paridad, plan de migración, análisis de proyecto, README del AI Assistant y CHANGELOG (la information vigente está en las guías de `Docs/` y en `.context/`).
- ✅ **Adopción SDD**: creados `.context/` (CONTEXT, ROADMAP, STATE, DECISIONS, PATTERNS, WORKFLOW) y `.prompts/`.
- ✅ **Limpieza del repositorio**: eliminados `__pycache__`, `.bak`, `.pytest_cache`, `piedra_papel_tijeras.py` y `models.json`.
- ✅ **Scripts reubicados**: `run.sh` y `run_tests.sh` movidos a `scripts/`.

### v4.0 (Modular Architecture) - Febrero 2026
- ✅ **Arquitectura Modular**: Refactorización masiva organizando el proyecto en `core/`, `ui/`, `ai/`, `terminal/` y `navigation/`.
- ✅ **Estabilidad de Imports**: Eliminadas las dependencias circulares mediante re-exports en `__init__.py`.
- ✅ **Test Coverage Exhaustivo**: Ampliadas las pruebas unitarias a más de 60 tests cubriendo todos los módulos.

### v3.9.5 (AI Context & Fixes Edition) - Febrero 2026
- ✅ **Prompt Enforcement**: Sistema de instrucciones estrictas para garantizar salida de texto plano (sin JSON/Markdown accidental).
- ✅ **Dynamic Context Switch**: La IA ahora prioriza automáticamente la carpeta abierta en el explorador de archivos como raíz del proyecto.
- ✅ **Ghost Text Fix**: Corregida la duplicación de código en el autocompletado mediante recorte de solapamiento.
- ✅ **Optimize Code Pro**: Rediseño de la función para devolver código optimizado listo para insertar.
- ✅ **Read-only AI Dialogs**: Los diálogos informativos ahora son no editables para mayor consistencia.

### v3.9 (AI Streaming Edition) - Febrero 2026

### v3.8 (Consolidated Edition) - Enero 2026
- ✅ **Optimización de IA**: Implementación de caché LRU y llamadas síncronas.
- ✅ **Arquitectura Desacoplada**: Implementación completa de `EventBus`.
- ✅ **Terminal Modular**: Separación de lógica backend y frontend.
- ✅ **Gestor de Ghost Text**: Lógica de sugerencias fantasma independiente.
- ✅ **Limpieza de Código**: Modularización masiva de `editor_view_v3.py`.

### v3.7 (Multi-Model AI & Refactored UI) - Enero 2026
- ✅ **Soporte Multi-Modelo**: Integración de **LiteLLM** permitiendo usar Gemini, OpenAI, Anthropic y más.
- ✅ **Refactorización de Settings**: Interfaz de configuración dividida en diálogos independientes (Appearance, Panels, AI Settings).
- ✅ **Modernización de UI**: Nueva ventana de **Find References** interactiva y popup de autocompletado ajustable al tema (Light/Dark).
- ✅ **Sync de Proyecto**: El árbol de archivos ahora se sincroniza automáticamente al abrir archivos de diferentes directorios.
- ✅ **Cliente de IA Unificado**: Refactorización de `AIAssistant` para usar un cliente abstracto y desacoplado.

### v3.5 (Interactive & Optimized) - Diciembre 2025
- ✅ **Terminal Interactivo**: Soporte completo para `input()`, permitiendo interactuar con scripts directamente.
- ✅ **Estabilidad de Terminal**: Implementado **batching** para la salida de texto, evitando texto amontonado o duplicado.
- ✅ **Expansión de IA**: Selección de **13 modelos específicos** para programación en el panel de Settings.
- ✅ **Modularización de Core**: Extracción de `ai_handler`, `file_handler` y `menu_bar` de la clase `App` principal.
- ✅ **Corrección de Shortcuts**: Arreglados errores de `Ctrl+X` y `Ctrl+V` que causaban doble pegado o fallos de selección.
- ✅ **Optimización de Highlighting**: Mejorado el sistema de resaltado con debouncing y combinación de tokens.
- ✅ **Nuevos Diálogos**: Ventanas personalizadas de "Shortcuts" (scrollable) y "About" premium.

### v3.2 (UI & Chat Refactor) - Diciembre 2025
- ✅ **Chat con Streaming**: Se modernizó por completo el panel de chat de Gemini. Ahora mantiene un historial persistente y muestra las respuestas de la IA en tiempo real (palabra por palabra).
- ✅ **Protección de UI**: Los paneles de la terminal y del historial del chat ahora son de solo lectura para prevenir ediciones accidentales.
- ✅ **Suite de Tests Mejorada**: Implementación de mocks para la API de Gemini y aumento de la cobertura de código al 39%.
- ✅ **Robustez de Módulos**: Los componentes principales (`tab_manager.py`, `text_area.py`) ahora pueden importarse sin dependencias de UI, facilitando el testing automatizado.
- ✅ **Corrección de Bugs Críticos**: Solucionados errores de renderizado de iconos y el `NameError` del contexto de IA.

### v3.1 (Context-Aware AI) - Diciembre 2025
- ✅ **IA con Contexto de Proyecto**: El asistente ahora analiza los archivos abiertos y la estructura del proyecto para ofrecer respuestas más inteligentes.
- ✅ **Chat Contextual**: Añadida casilla en el panel de chat para incluir el contexto del proyecto en la conversación.
- ✅ **Limpieza de Salida de IA**: Se eliminan automáticamente los delimitadores de código (´´´) de las respuestas de la IA.

### v3.0 (Hardened Edition) - Diciembre 2025
- ✅ Syntax highlighting asíncrono (0ms lag)
- ✅ Sistema de feedback visual
- ✅ Sistema de logging completo
- ✅ Validación y sanitización robusta
- ✅ Type hints completos
- ✅ Event Bus implementado
- ✅ Tests básicos (17 tests)
- ✅ Documentación completa

### v2.1 - Anterior
- Multi-tab funcional
- IA Assistant integrado
- Terminal integrado
- Temas Light/Dark

## 🏆 Métricas de Calidad

| Categoría | Puntuación |
|-----------|------------|
| Funcionalidad | 9/10 ⭐⭐⭐⭐⭐ |
| Código | 9/10 ⭐⭐⭐⭐⭐ |
| Seguridad | 9/10 ⭐⭐⭐⭐⭐ |
| UX | 10/10 ⭐⭐⭐⭐⭐ |
| Performance | 9/10 ⭐⭐⭐⭐⭐ |
| **TOTAL** | **9/10** ⭐⭐⭐⭐⭐ |

## 📄 Licencia

MIT License - Ver [LICENSE](LICENSE) para más detalles

---

## 🙏 Agradecimientos

- CustomTkinter por la UI moderna
- Pygments por el syntax highlighting
- Jedi por el autocompletado
- Google Gemini por la integración de IA

---

**NanoEditor v4.0** - Editor de código profesional, modular, optimizado y listo para escalar ✨

