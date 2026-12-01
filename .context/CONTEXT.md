# CONTEXT - NanoEditor

> Archivo de contexto generado por `/adopt`. Fuente de verdad del proyecto.
> Última actualización: 2026-10-15

## 🎯 Visión Global

**NanoEditor v4.0 (Modular Edition)** es un editor de código de escritorio moderno y ligero con interfaz estilo VS Code, integración completa de IA multi-modelo (chat en tiempo real, ghost text y agente autónomo), terminal integrado, gestión Git, depuración y navegación/refactorización de código.

- **Estado declarado:** Production Ready ✅
- **Tipo:** Aplicación de escritorio (GUI)
- **Licencia:** MIT

## 🏗️ Stack Tecnológico (versiones exactas)

| Componente | Tecnología | Versión |
| :--- | :--- | :--- |
| Lenguaje | Python | 3.11+ (pyc compilados con 3.12) |
| GUI | CustomTkinter | >= 5.0.0 |
| Resaltado de sintaxis | Pygments | >= 2.15.0 |
| Inteligencia de código | Jedi | >= 0.19.0 |
| Iconografía | tkfontawesome | >= 0.1.0 |
| IA multi-modelo | LiteLLM | >= 1.0.0 |
| Build helpers | scikit-build, cmake | (sin pin) |
| Tests | pytest, pytest-asyncio, pytest-mock | (ver tests/) |

**Proveedores IA soportados:** Gemini (13 modelos), OpenAI, Anthropic, DeepSeek, Groq (vía LiteLLM).

## 📁 Estructura de Carpetas

```
Nano-Editor/
├── main.py                 # Punto de entrada → core.editor_view.App
├── config.py               # Config + carga/guardado de .env
├── event_bus.py            # Event-Driven Architecture (pub/sub)
├── logger.py               # Logging centralizado
├── core/                   # 🧱 Motor: editor, tabs, highlight, files, git, debugger, refactoring, workspace, tasks
├── ai/                     # 🤖 IA: client, agent, assistant, tools, security, ghost_text, prompts
├── ui/                     # 🖥️ GUI: sidebar, file_tree, panels (ai, agent, git, debug), dialogs
├── terminal/               # 💻 Terminal: panel + process manager (Pty/Subprocess)
├── navigation/             # 🧭 Navegación: goto_definition, project_context, project_search
├── plugins/                # 🧩 API de plugins, manager, hot-reload e importador de temas
├── tests/                  # 🧪 Suite de tests (pytest)
├── scripts/                # Scripts de setup/test manuales (.sh, .py)
├── Docs/                   # Documentación histórica y guías (READMEs, roadmaps, guías)
├── legacy/                 # 💾 Versiones antiguas (v1, v2, v3 planas)
├── .nano/                  # Estado en runtime: session.json, tasks.json
└── .context/               # 📌 Metodología SDD (este directorio)
```

## 🗃️ Entidades de Datos Principales

- `session.json` — sesión del editor (archivos abiertos, estado de UI). Ubicación: `.nano/`
- `tasks.json` — tareas del workspace/ejecución. Ubicación: `.nano/`
- `plugins.json` — estado activo/inactivo de los plugins del workspace. Ubicación: `.nano/`
- Los plugins se instalan como ficheros `.py` en `.nano/plugins/` de cada workspace.
- `.env` — configuración y claves de API (NO versionar secretos).
- `.bak` — backups automáticos de archivos editados.

## 📜 Reglas de Negocio Fijas

1. **Idioma del código:** identificadores y nombres en **inglés**.
2. **Comentarios y documentación de usuario:** en **español**.
3. **Tests obligatorios:** todo módulo nuevo debe incluir pruebas (pytest).
4. **Operaciones de disco:** usar `core/file_handler.py` (no acceso directo disperso). Límite de archivo: 10MB.
5. **Ejecución de comandos shell:** sanitizar con `shlex` y pasar por `ai/security.py` (Human-in-the-loop).
6. **Desacoplamiento:** comunicación entre componentes mediante `event_bus.py` (evitar dependencias circulares).
7. **Imports absolutos:** importar por paquete (`from core.x import Y`), no relativos profundos.
8. **Configuración:** nunca hardcodear secretos; usar `config.py` / `.env`.

## 📌 Puntos de Entrada

- **App (GUI):** `core/editor_view.py` → clase `App`
- **Ejecución:** `python3 main.py` (o `./scripts/run.sh`, que activa el venv)
- **Configuración global:** instancia singleton `config` en `config.py`
