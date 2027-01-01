# TAREAS DEL PROYECTO - NanoEditor (Fase 3)

> Fase 3: **Extensibilidad, Snippets, Testing e IA** — planificada el 2026-10-21.
> 127 tareas: **117 IA** (106 ejecutables completadas + 2 descartadas + 9 pendientes) + **10 humanas (completadas)**.
> Divisible en **4 partes** de 12 tareas, más propuestas de Fase 4, 3 de mantenimiento/UX y 4 de metodología SDD para el agente. Fase 2 (cerrada) archivada en `.tasks/TASKS_FASE2.md`.

## 🧩 Partes de ejecución

| Parte | Enfoque | Tareas | Ejecutables | Bloqueadas |
| :--- | :--- | :--- | :--- | :--- |
| 1 | Cierre del debugger + base del runner de tests | T-001 … T-010, T-028, T-029 | 12 | 0 |
| 2 | Extensibilidad (plugins) + Test Explorer y cobertura | T-011 … T-017, T-020, T-030 … T-033 | 12 | 0 |
| 3 | Snippets + performance + bucle del agente | T-021 … T-025, T-027, T-034 … T-036, T-039, T-042, T-043 | 12 | 0 |
| 4 | Features avanzadas de IA y plugins (decisiones resueltas) | T-018, T-019, T-026, T-037, T-038, T-040, T-041, T-044 … T-048 | 10 | 0 |

| ID | Tarea | Dueño | Estado | Depende de | Bloquea a | Modelo sugerido |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| T-001 | Botón "Recargar configuraciones" de `launch.json` en el panel de debug | IA | ✅ Hecho | - | T-002 | mimo-v2.6-flash |
| T-002 | "Run" ejecuta la entrada de la configuración seleccionada | IA | ✅ Hecho | T-001 | T-010 | mimo-v2.6-flash |
| T-003 | Breakpoints: ruta completa en tooltip para desambiguar homónimos | IA | ✅ Hecho | - | T-010 | mimo-v2.6-flash |
| T-004 | Selector de scope (locals/globals) en el inspector de variables | IA | ✅ Hecho | - | T-005, T-010 | deepseek-v4.1-flash |
| T-005 | Watch expressions: evaluación de expresiones en el frame pausado | IA | ✅ Hecho | T-004 | T-010 | glm-5.3-flash |
| T-006 | Popup de valores largos (valor completo con wrap) | IA | ✅ Hecho | - | T-010 | space-bunny |
| T-007 | Mostrar argumentos de cada frame en el call stack | IA | ✅ Hecho | - | T-010 | deepseek-v4.1-flash |
| T-008 | Entrada de comandos pdb manuales en la consola de debugging | IA | ✅ Hecho | - | T-010 | space-bunny |
| T-009 | Iconos: `tksvg.SvgImage` → `CTkImage` (PIL) + soporte HiDPI | IA | ✅ Hecho | - | T-010 | deepseek-v4.1-flash |
| T-010 | Tests de regresión de las mejoras UX del debugger | IA | ✅ Hecho | T-001, T-002, T-003, T-004, T-005, T-006, T-007, T-008, T-009 | - | big-pickle |
| T-011 | `plugins/plugin_api.py`: API pública (comandos, hooks, providers) | IA | ✅ Hecho | - | T-012, T-013, T-015 | nemotron-3-ultra |
| T-012 | `plugins/plugin_manager.py`: discovery y carga/descarga de plugins | IA | ✅ Hecho | T-011 | T-014, T-015, T-016, T-017, T-018, T-019, T-020 | deepseek-v4.1-flash |
| T-013 | Registro de comandos de plugins en la UI (menú / barra) | IA | ✅ Hecho | T-011 | T-016 | space-bunny |
| T-014 | Hot-reload: detección de cambios en los ficheros del plugin | IA | ✅ Hecho | T-012 | T-020 | deepseek-v4.1-flash |
| T-015 | Resolución de dependencias entre plugins y detección de conflictos | IA | ✅ Hecho | T-011, T-012 | T-020 | nemotron-3-ultra |
| T-016 | `ui/extensions_panel.py`: listar, activar/desactivar y detalles | IA | ✅ Hecho | T-012, T-013 | T-020 | space-bunny |
| T-017 | Temas de terceros: import de `.json` de VSCode y aplicación en runtime | IA | ✅ Hecho | T-012 | T-020 | deepseek-v4.1-flash |
| T-018 | Sandboxing de plugins (fs, subprocess, red) + tests | IA | ✅ Hecho | T-012 | - | nemotron-3-ultra |
| T-019 | Cliente de marketplace: descarga e instalación de extensiones + tests | IA | ⛔ Descartada | - | - | glm-5.3-flash |
| T-020 | Tests del núcleo del sistema de plugins (unit + integración) | IA | ✅ Hecho | T-012, T-014, T-015, T-016, T-017 | - | deepseek-v4.1-flash |
| T-021 | `core/snippets/snippet_manager.py`: motor de parsing (`$1`, `${1:default}`) | IA | ✅ Hecho | - | T-022, T-023, T-024, T-025, T-026 | deepseek-v4.1-flash |
| T-022 | Biblioteca de snippets por lenguaje (ficheros JSON) | IA | ✅ Hecho | T-021 | T-024, T-025 | mimo-v2.6-flash |
| T-023 | Variables contextuales de snippet (`TM_FILENAME`, clase, función) | IA | ✅ Hecho | T-021 | T-025 | deepseek-v4.1-flash |
| T-024 | Import de snippets de VSCode (`.code-snippets`) | IA | ✅ Hecho | T-021, T-022 | T-027 | deepseek-v4.1-flash |
| T-025 | UI: popup de sugerencias de snippets e inserción con placeholders | IA | ✅ Hecho | T-021, T-022, T-023 | T-027 | space-bunny |
| T-026 | Generación de snippets con IA (tool `create_snippet`) + tests | IA | ✅ Hecho | T-021 | - | glm-5.3-flash |
| T-027 | Tests de snippets (motor, variables, import, biblioteca) | IA | ✅ Hecho | T-021, T-022, T-023, T-024, T-025 | - | deepseek-v4.1-flash |
| T-028 | `core/testing/test_runner.py`: discovery (pytest) y ejecución en hilo | IA | ✅ Hecho | - | T-029, T-030, T-031, T-033 | deepseek-v4.1-flash |
| T-029 | Modelo de resultados de test (estado, duración, traceback) | IA | ✅ Hecho | T-028 | T-030, T-035 | deepseek-v4.1-flash |
| T-030 | `ui/test_explorer.py`: árbol de tests y resultados en vivo | IA | ✅ Hecho | T-028, T-029 | T-035 | space-bunny |
| T-031 | Integración de `coverage.py` y lectura de los datos de cobertura | IA | ✅ Hecho | T-028 | T-032 | deepseek-v4.1-flash |
| T-032 | Visualización de cobertura en el editor (líneas cubiertas por fichero) | IA | ✅ Hecho | T-031 | - | space-bunny |
| T-033 | Tests de integración/E2E del runner de tests | IA | ✅ Hecho | T-028, T-029 | - | deepseek-v4.1-flash |
| T-034 | Tests de performance (arranque, highlight, ficheros grandes) | IA | ✅ Hecho | - | - | mimo-v2.6-flash |
| T-035 | Persistencia del histórico de ejecuciones y configuración del runner | IA | ✅ Hecho | T-029, T-030 | - | deepseek-v4.1-flash |
| T-036 | Bucle de `tool_calls` hasta cumplir el objetivo (sin depender de plan externo) | IA | ✅ Hecho | - | T-041, T-042, T-044, T-045, T-047, T-048 | nemotron-3-ultra |
| T-037 | Tool `search_web` (Tavily, `SEARCH_API_KEY`) + tests | IA | ✅ Hecho | - | - | glm-5.3-flash |
| T-038 | Tool `read_url_content` + tests | IA | ✅ Hecho | - | - | deepseek-v4.1-flash |
| T-039 | Tool `notify_user` (notificación no bloqueante en la UI) + tests | IA | ✅ Hecho | - | - | mimo-v2.6-flash |
| T-040 | Tool `browser_action` (Playwright) + tests | IA | ⛔ Descartada | - | - | glm-5.3-flash |
| T-041 | Bucle CoT explícito ("Thinking") con streaming visible | IA | ✅ Hecho | T-036 | - | glm-5.3-flash |
| T-042 | Auto-Bug Detection: análisis de fallos de terminal | IA | ✅ Hecho | T-036 | T-043 | glm-5.3-flash |
| T-043 | Explicación dinámica de errores de terminal | IA | ✅ Hecho | T-042 | - | deepseek-v4.1-flash |
| T-044 | Panel de Progreso Agéntico (task boundaries) en `ui/agent_panel.py` | IA | ✅ Hecho | T-036 | - | big-pickle |
| T-045 | Visor de artefactos (`implementation_plan.md`, `walkthrough.md`) | IA | ✅ Hecho | T-036 | - | space-bunny |
| T-046 | Cache de respuestas frecuentes (sólo lectura, TTL 1 h) | IA | ⏳ Pendiente | T-101 | - | deepseek-v4.1-flash |
| T-047 | Code review automático (tool `code_review`) + tests | IA | ✅ Hecho | T-036 | - | glm-5.3-flash |
| T-048 | Tests del bucle del agente (regresión del loop y del output) | IA | ✅ Hecho | T-036 | - | big-pickle |
| T-H101 | Aprobar el orden/prioridad de los módulos de la Fase 3 | Humano | ✅ Hecho | - | T-001 (arranque de fase) | - |
| T-H102 | Aprobar la política de sandboxing de plugins (superficie de API permitida) | Humano | ✅ Hecho | - | T-018 | - |
| T-H103 | Elegir proveedor de búsqueda web y configurar su API key | Humano | ✅ Hecho | - | T-037 | - |
| T-H104 | Decidir si `browser_action` (Playwright) entra en el alcance | Humano | ✅ Hecho | - | T-040 | - |
| T-H105 | Definir el endpoint/índice del marketplace u omitir el marketplace | Humano | ✅ Hecho | - | T-019 | - |
| T-H106 | Revisión UX de Extensions / Snippets / Test Explorer | Humano | ✅ Hecho | - | cierre de fase | - |
| T-H107 | Revisión de prompts de IA y de los datos enviados a terceros | Humano | ✅ Hecho | - | T-026, T-041, T-047 | - |
| T-H108 | Política de cache (qué se cachea, TTL, privacidad) | Humano | ✅ Hecho | - | T-046 | - |

## 🚧 Propuestas de Fase 4 (backend OpenCode, skills y modelos)

> Volcadas desde `/sdcard/Documents/Inf_repair/PLAN_TAREAS_PROPUESTAS.md`. Origen: decisiones de este chat + validaciones V-1…V-4 ya ejecutadas.
> LiteLLM sigue siendo el backend por defecto; OpenCode se añade como opcional. Para ver detalle de aceptación y secuenciación, ver el plan indicado.

| ID | Tarea | Dueño | Estado | Depende de | Bloquea a | Modelo sugerido |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| T-049 | `ai/backend.py`: contrato `Backend`, `LiteLLMBackend` y factory lazy en `ai/client.py` | IA | ✅ Hecho | - | T-050, T-051, T-056 | nemotron-3-ultra |
| T-050 | `OpenCodeBackend` sobre ACP real (JSON-RPC por líneas, `cwd` absoluto, permisos, `session/update`) | IA | ✅ Hecho | T-049 | T-052, T-054, T-056 | nemotron-3-ultra |
| T-051 | Selector de backend en `SettingsPanel` (`AI_BACKEND`) + evento `AI_BACKEND_CHANGED` + fallback | IA | ✅ Hecho | T-049 | - | space-bunny |
| T-052 | `ai/opencode_catalog.py`: skills/comandos de `.opencode/` y `~/.config/opencode/`, selección manual y recarga | IA | ✅ Hecho | T-050 | T-053 | deepseek-v4.1-flash |
| T-053 | Auto-inyección de skills (`AI_SKILLS_AUTO=true`, aviso visible, máx. 1-2) | IA | ✅ Hecho | T-052 | - | glm-5.3-flash |
| T-054 | Serialización por sesión ACP (lock/queue local, sin cola global) | IA | ✅ Hecho | T-050 | T-056 | deepseek-v4.1-flash |
| T-055 | `ai/model_catalog.py`: modelos locales de LiteLLM + listado vivo, y exponer `GROQ_API_KEY` | IA | ✅ Hecho | - | T-056 | deepseek-v4.1-flash |
| T-056 | Tests de contrato e integración de los backends y del catálogo | IA | ✅ Hecho | T-049, T-050, T-052, T-054, T-055 | - | big-pickle |
| T-H109 | Decidir si OpenCode es backend opcional o por defecto y quién gestiona credenciales | Humano | ✅ Hecho | - | T-050, T-051 | - |
| T-H110 | Decidir si la auto-inyección de skills queda desactivada por defecto | Humano | ✅ Hecho | - | T-053 | - |

## 🔧 Mantenimiento y UX (registradas 2026-12-03)

> Aspectos reportados por el usuario. LSP/autocompletado en tiempo real con Jedi queda como **decisión futura** (post-consolidación/Fase 4); no se planifica implementación ahora.

| ID | Tarea | Dueño | Estado | Depende de | Bloquea a | Modelo sugerido |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| T-057 | Sanitizar autocompletado IA: filtrar errores/cuotas/timeouts/tracebacks antes de insertar sugerencias; no mostrar texto no-código en ghost/popup; tests | IA | ✅ Hecho | - | - | deepseek-v4.1-flash |
| T-058 | File tree: refrescar/revelar al cambiar proyecto, directorio o archivo activo; suscribir eventos necesarios y añadir tests de regresión | IA | ✅ Hecho | - | - | deepseek-v4.1-flash |
| T-059 | GUI: limitar temas de sintaxis y fuentes a una lista curada de “más usados”; si se añade selector de familia de fuente, usar lista corta y no enumerar todas las del sistema | IA | ✅ Hecho | - | - | space-bunny |

## 🧭 Metodología SDD para el agente (registradas 2026-12-04)

> El usuario quiere que el agente use por defecto el mismo enfoque SDD de este proyecto, con skills/comandos/agentes editables por workspace y control visible de tareas.

| ID | Tarea | Dueño | Estado | Depende de | Bloquea a | Modelo sugerido |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| T-060 | Bundle `.opencode/` con skills, commands y agent de la metodología SDD; copia editable en `<workspace>/.nano/opencode/` | IA | ✅ Hecho | - | T-061, T-063 | nemotron-3-ultra |
| T-061 | `ai/sdd_catalog.py`: descubrir defaults + overrides, validar metadatos e inyectar 1-2 skills al prompt con aviso (T-H107) | IA | ✅ Hecho | T-060 | T-063 | deepseek-v4.1-flash |
| T-062 | Plan visible obligatorio: crear/actualizar `.nano/agent_task.md` con partes, métodos, herramientas y estados `[ ]/[-]/[x]`; abrirlo en el editor y actualizarlo tras cada acción | IA | ✅ Hecho | T-060 | T-063 | glm-5.3-flash |
| T-063 | UI para listar, activar, editar y restaurar skills/comandos/agentes del workspace | IA | ✅ Hecho | T-060, T-061, T-062 | - | space-bunny |

## 🚀 Fase 4: enrutamiento dual de IA, CLI/MCP y comandos genéricos (registradas 2026-12-11)

> Derivadas del ADR-006. Diseño: `Docs/specs/2026-12-11-ai-backend-routing-design.md`. Plan: `Docs/plans/2026-12-11-ai-backend-routing.md`.
> LiteLLM sigue siendo el default; OpenCode es opcional y no se modifica su configuración global.

| ID | Tarea | Dueño | Estado | Depende de | Bloquea a | Modelo sugerido |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| T-064 | `ai/cli_contract.py` + `ai/opencode_cli_backend.py`: contrato `CliSpec` y adaptador `opencode run --format json --model <OPENCODE_MODEL> --session <id>` con parser JSONL | IA | ✅ Hecho | - | T-067, T-069 | nemotron-3-ultra |
| T-065 | Catálogo completo de OpenCode: unir `opencode models` con `https://opencode.ai/inference/v1/models` y mostrar todos los proveedores | IA | ✅ Hecho | - | T-072 | deepseek-v4.1-flash |
| T-066 | Caché de modelos LiteLLM en `.nano/model_catalog.json`: guardar al refrescar y leer al arrancar | IA | ✅ Hecho | - | T-072 | deepseek-v4.1-flash |
| T-067 | Cliente de asistencia: enrutar Explain/Fix/Docstring/Translate/Optimize, autocompletado y generador de snippets al backend derivado | IA | ✅ Hecho | T-064 | T-073 | nemotron-3-ultra |
| T-068 | Metodología por backend: bundle SDD solo con LiteLLM; catálogo OpenCode con OpenCode, sin duplicar prompts | IA | ✅ Hecho | - | T-073 | glm-5.3-flash |
| T-069 | Fallback `opencode-sdk` opcional: cadena ACP → CLI → SDK → LiteLLM sin romper si no está instalado | IA | ✅ Hecho | T-064 | T-073 | deepseek-v4.1-flash |
| T-070 | Servidor MCP `ai/nano_mcp_server.py`: `tools/list`/`tools/call`, aprobación por EventBus y ejecución en `ToolRegistry` | IA | ✅ Hecho | - | T-071, T-073 | nemotron-3-ultra |
| T-071 | Panel IA con modo OpenCode interactivo (PTY separado de la terminal del editor) y toolbar específica | IA | ✅ Hecho | T-070 | T-073 | space-bunny |
| T-072 | UI de estados: proveedores/modelos completos, origen del catálogo, avisos de backend y fallback | IA | ✅ Hecho | T-065, T-066 | T-073 | space-bunny |
| T-073 | Tests de integración y documentación del nuevo flujo (CLI, SDK, MCP, panel y limitaciones) | IA | ✅ Hecho | T-067, T-068, T-069, T-070, T-071, T-072 | - | big-pickle |
| T-074 | Dispatcher genérico de comandos: descubrir `.md` de OpenCode global, workspace, bundle y `.nano/commands/`; expansion de `$ARGUMENTS`, override de agente/modelo y botón «Nuevo comando» | IA | ✅ Hecho | - | T-073 | deepseek-v4.1-flash |
| T-075 | Conectar automáticamente el servidor MCP de NanoEditor a la sesión OpenCode: inyectar `mcp.servers.nanoeditor` por `OPENCODE_CONFIG_CONTENT` en `AISessionPanel`/CLI y pasar `mcpServers` en `session/new` de ACP; verificar aprobación ✅/❌ | IA | ✅ Hecho | T-076 | T-104 | opencode · 2026-12-31 |
| T-076 | Registrar `opencode-python-sdk` en `requirements-optional.txt` (o documentar su instalación) para futuros `pip install -r ...`; verificar que `available_backends()` lo incluya tras instalar | IA | ✅ Hecho | T-098 | T-075 | opencode · 2026-12-31 |
| T-087 | Infraestructura i18n: `i18n.py`, `locales/es.json`/`en.json`, `LANGUAGE`, evento `LANGUAGE_CHANGED`, fallback a inglés | IA | ⬜ Pendiente | T-105 | T-088 | deepseek-v4.1-flash |
| T-088 | Traducir menús, paneles y diálogos con `t(...)` y actualizar en caliente | IA | ⬜ Pendiente | T-087 | T-089 | space-bunny |
| T-089 | Directiva de idioma de respuesta: `RESPONSE_LANGUAGE=es` en prompts del agente, asistencia, autocompletado, snippets y backends OpenCode | IA | ⬜ Pendiente | T-088 | T-090 | deepseek-v4.1-flash |
| T-090 | Documentar idiomas y actualizar paneles About/Shortcuts con funciones, atajos y versión reales | IA | ⬜ Pendiente | T-089, T-104, T-108 | T-107 | big-pickle |
| T-091 | Test Explorer: seguir `WORKSPACE_CHANGED`, recrear `TestRunner` con el root activo y refrescar | IA | ✅ Hecho | T-109 | T-093 | deepseek-v4.1-flash · 2026-12-22 · 696e186 |
| T-092 | File tree: botones Nuevo archivo/Nueva carpeta/Recargar, watcher de cambios y `reveal_file()` sin fijar subcarpeta como raíz | IA | ✅ Hecho | T-096 | T-098 | agy · opencode · 2026-12-25 · edafa97 |
| T-093 | Editor: recargar archivo modificado externamente si el buffer está limpio; avisar si está sucio | IA | ✅ Hecho | T-091 | T-096 | deepseek-v4.1-flash · 2026-12-22 · d84e885 |
| T-094 | Auditoría de atajos: tabla central, resolver duplicado `Ctrl+L` y generar Shortcuts desde la tabla | IA | ✅ Hecho | T-099 | T-103 | deepseek-v4.1-flash · 2026-12-13 · a8d3d28 |
| T-095 | Autocompletado: mover cómputo a hilo de fondo con sondeo `after()` y cerrar popup con Esc/Tab | IA | ✅ Hecho | T-103 | T-102 | deepseek-v4.1-flash · 2026-12-14 · 8ddff45 |
| T-096 | Layout: reconfigurar pesos del grid al ocultar/mostrar terminal, panel IA y árbol para expandir el editor | IA | ✅ Hecho | T-093 | T-092 | space-bunny · 2026-12-23 · a6069ab |
| T-097 | Auto-indent al pulsar Enter y ancho de tabulación fijo de 4 espacios | IA | ✅ Hecho | T-100 | T-108 | deepseek-v4.1-flash · 2026-12-14 · 298a694 |
| T-098 | Sesión: guardar/restaurar `font_family`, `appearance_mode`, `AI_BACKEND`, `OPENCODE_MODEL` y backends por función | IA | ✅ Hecho | T-092 | T-076 | opencode · 2026-12-31 |
| T-099 | Reemplazo de prefijo en los 4 caminos de autocompletado (Jedi, IA, snippets y ghost text) para evitar `claclass` | IA | ✅ Hecho | - | T-094 | deepseek-v4.1-flash · 2026-12-13 · 62a77f8 |
| T-102 | Autocompletado estilo VS Code: mantener el popup abierto mientras se escribe y re-filtrar sugerencias en vez de cerrarlo | IA | ✅ Hecho | T-095 | T-100 | deepseek-v4.1-flash · 2026-12-14 · 8ddff45 |
| T-100 | Proveedor estático de keywords/snippets por lenguaje desde JSON, combinado con Jedi y la biblioteca | IA | ✅ Hecho | T-102 | T-097 | deepseek-v4.1-flash · 2026-12-14 · 8ddff45 |
| T-101 | Adaptador LSP opcional por lenguaje (JSON-RPC stdio, activable en Settings, arranque bajo demanda) | IA | ⬜ Pendiente | T-107, T-100 | T-046 | nemotron-3-ultra |
| T-103 | Sincronizar el bundle `.opencode/` con la metodología express (9 skills, `/verify`, `/deliver`, `/flujo`, `/manual`, `delivery-guard`) y actualizar documentación | IA | ✅ Hecho | T-094 | T-095 | deepseek-v4.1-flash · 2026-12-14 · 8ddff45 |
| T-104 | Unificar solo las dos pestañas de `AISessionPanel` en una vista "IA Chat" con selector de backend, renombrar etiquetas "Gemini" engañosas y añadir etiquetas/puente con el Nano-Agent («Delegar al agente» / «Ver en chat»); `AgentPanel` queda fuera del alcance | IA | ✅ Hecho | T-075, T-094 | T-106 | opencode · 2027-01-01 |
| T-105 | Persistir historial de conversaciones en `.nano/chat/` y reanudar por backend (LiteLLM, CLI con `--session`, ACP con `sessionId`) | IA | ⬜ Pendiente | T-106, T-098, T-103, T-104 | T-087 | deepseek-v4.1-flash |
| T-106 | Visor estructurado de eventos ACP en el panel IA (pensamiento, tools, comandos, permisos) y slash commands con registro extensible de TUI (opencode, agy) | IA | ⬜ Pendiente | T-104, T-075 | T-105 | deepseek-v4.1-flash |
| T-107 | Terminal PTY integrable en el panel IA con registry de TUI (opencode, agy), backend `pexpect` y render ANSI; reemplaza el backend por pipes limitado | IA | ⬜ Pendiente | T-090, T-106 | T-101 | nemotron-3-ultra |
| T-108 | Comandos de edición estilo VS Code (undo/redo, duplicar/eliminar/mover línea, comentar, insertar línea, indentar) registrados en la tabla central de atajos | IA | ✅ Hecho | T-097, T-094 | T-109 | deepseek-v4.1-flash · 2026-12-14 · 298a694 |
| T-109 | Menú contextual del editor con clic derecho: edición, refactorización, autocompletado y acciones IA reutilizando los mismos callbacks | IA | ✅ Hecho | T-108 | T-091 | space-bunny · 2026-12-14 · 298a694 |
| T-110 | Evitar la superposición del popup de Jedi sobre el de snippets al pulsar Ctrl+Shift+Space (exclusión mutua y descarte de resultados en vuelo) | IA | ✅ Hecho | T-095, T-025 | T-111 | deepseek-v4.1-flash · 2026-12-15 · db0fd03 |
| T-111 | Navegación paginada (scroll) en el menú contextual largo del editor, con rueda del ratón y entradas Anterior/Siguiente | IA | ✅ Hecho | T-110, T-109 | T-112 | space-bunny · 2026-12-15 · db0fd03 |
| T-112 | Ocultar el menú contextual con clic izquierdo, clic derecho posterior, Esc y clics en otras zonas de la GUI | IA | ✅ Hecho | T-111 | T-113 | space-bunny · 2026-12-15 · db0fd03 |
| T-113 | Comandos de edición (deshacer/rehacer/duplicar/eliminar/mover/insertar/comentar/indentar) en el menú Selection de la barra superior | IA | ✅ Hecho | T-108, T-109 | - | deepseek-v4.1-flash · 2026-12-15 · db0fd03 |
| T-114 | Documentar el esquema JSON de la biblioteca de snippets y los lenguajes integrados | IA | ✅ Hecho | T-100 | - | deepseek-v4.1-flash · 2026-12-15 · db0fd03 |
| T-115 | Mantener visible el popup de snippets al soltar Ctrl+Shift+Space (la tecla liberada no debe re-filtrar con prefijo vacío y cerrarlo) | IA | ✅ Hecho | T-110, T-102 | T-116 | hy4-flash-free · 2026-12-16 |
| T-116 | Cerrar el desplegable de la barra superior con clic fuera o Escape, con ciclo de vida sin fugas (patrón T-112) | IA | ✅ Hecho | T-113, T-112 | - | hy4-flash-free · 2026-12-16 |
| T-117 | Cerrar correctamente el desplegable de la barra superior al hacer clic en sus botones (el evento llega al canvas interno del `CTkButton`), sin cerrar el menú recién abierto | IA | ✅ Hecho | T-116 | - | hy4-flash-free · 2026-12-16 |
| T-118 | Añadir 15 bibliotecas de snippets por lenguaje (bash, sql, json, markdown, yaml, php, csharp, kotlin, swift, ruby, lua, jsx, vue, dockerfile, gitignore) con validación de JSON y expansión | IA | ✅ Hecho | T-114 | T-119 | hy4-flash-free · 2026-12-16 |
| T-119 | Honrar el campo `prefix` declarado con fallback a la clave, ampliar el mapa de extensiones y resolver nombres especiales (`Dockerfile`, `.gitignore`, `.jsx`/`.tsx` → `jsx`) | IA | ✅ Hecho | T-118 | - | hy4-flash-free · 2026-12-16 |
| T-120 | Sesión y workspace por proyecto: un único `.nano/session.json` en la raíz, `.nano/workspace.json` junto a él, restauración del último workspace antes de crear paneles y sin fallback al directorio de la aplicación | IA | ✅ Hecho | T-119 | - | hy4-flash-free · 2026-12-16 |
| T-121 | El scroll acompaña al cursor al insertar saltos de línea, con sincronización de números de línea | IA | ✅ Hecho | T-120 | T-122 | hy4-flash-free · 2026-12-18 |
| T-122 | Deshacer seguro: las cargas programáticas no ensucian la pila de undo y una pestaña Untitled no restaura el archivo anterior | IA | ✅ Hecho | T-121 | T-123 | hy4-flash-free · 2026-12-18 |
| T-123 | Retroceso inteligente por niveles de indentación estilo VS Code (tab stops de 4 columnas) | IA | ✅ Hecho | T-122 | T-124 | hy4-flash-free · 2026-12-18 |
| T-124 | Guías visuales de indentación: líneas verticales por nivel de bloque sin alterar el contenido | IA | ✅ Hecho | T-123 | T-125 | hy4-flash-free · 2026-12-18 |
| T-125 | Enrutamiento real del backend y modelo por función (autocompletado y generador de snippets) al cambiar backend en la UI | IA | ✅ Hecho | T-124 | T-126 | hy4-flash-free · 2026-12-18 |
| T-126 | Ninguna excepción de IA aparece o se inserta como autocompletado; fallback a LiteLLM con modelo válido | IA | ✅ Hecho | T-125 | T-127 | hy4-flash-free · 2026-12-18 |
| T-127 | session.json guarda y restaura la tipografía y el backend/modelo de IA por función | IA | ✅ Hecho | T-126 | hy4-flash-free · 2026-12-18 | - |
