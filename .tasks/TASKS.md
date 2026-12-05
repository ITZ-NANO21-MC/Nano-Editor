# TAREAS DEL PROYECTO - NanoEditor (Fase 3)

> Fase 3: **Extensibilidad, Snippets, Testing e IA** — planificada el 2026-10-21.
> 73 tareas: **63 IA** (53 ejecutables + 2 descartadas + 8 propuestas de Fase 4) + **10 humanas (completadas)**.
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
| T-018 | Sandboxing de plugins (fs, subprocess, red) + tests | IA | ⏳ Pendiente | T-012 | - | nemotron-3-ultra |
| T-019 | Cliente de marketplace: descarga e instalación de extensiones + tests | IA | ⛔ Descartada | - | - | glm-5.3-flash |
| T-020 | Tests del núcleo del sistema de plugins (unit + integración) | IA | ✅ Hecho | T-012, T-014, T-015, T-016, T-017 | - | deepseek-v4.1-flash |
| T-021 | `core/snippets/snippet_manager.py`: motor de parsing (`$1`, `${1:default}`) | IA | ✅ Hecho | - | T-022, T-023, T-024, T-025, T-026 | deepseek-v4.1-flash |
| T-022 | Biblioteca de snippets por lenguaje (ficheros JSON) | IA | ✅ Hecho | T-021 | T-024, T-025 | mimo-v2.6-flash |
| T-023 | Variables contextuales de snippet (`TM_FILENAME`, clase, función) | IA | ✅ Hecho | T-021 | T-025 | deepseek-v4.1-flash |
| T-024 | Import de snippets de VSCode (`.code-snippets`) | IA | ✅ Hecho | T-021, T-022 | T-027 | deepseek-v4.1-flash |
| T-025 | UI: popup de sugerencias de snippets e inserción con placeholders | IA | ✅ Hecho | T-021, T-022, T-023 | T-027 | space-bunny |
| T-026 | Generación de snippets con IA (tool `create_snippet`) + tests | IA | ⏳ Pendiente | T-021 | - | glm-5.3-flash |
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
| T-037 | Tool `search_web` (Tavily, `SEARCH_API_KEY`) + tests | IA | ⏳ Pendiente | - | - | glm-5.3-flash |
| T-038 | Tool `read_url_content` + tests | IA | ⏳ Pendiente | - | - | deepseek-v4.1-flash |
| T-039 | Tool `notify_user` (notificación no bloqueante en la UI) + tests | IA | ⏳ Pendiente | - | - | mimo-v2.6-flash |
| T-040 | Tool `browser_action` (Playwright) + tests | IA | ⛔ Descartada | - | - | glm-5.3-flash |
| T-041 | Bucle CoT explícito ("Thinking") con streaming visible | IA | ⏳ Pendiente | T-036 | - | glm-5.3-flash |
| T-042 | Auto-Bug Detection: análisis de fallos de terminal | IA | ⏳ Pendiente | T-036 | T-043 | glm-5.3-flash |
| T-043 | Explicación dinámica de errores de terminal | IA | ⏳ Pendiente | T-042 | - | deepseek-v4.1-flash |
| T-044 | Panel de Progreso Agéntico (task boundaries) en `ui/agent_panel.py` | IA | ⏳ Pendiente | T-036 | - | big-pickle |
| T-045 | Visor de artefactos (`implementation_plan.md`, `walkthrough.md`) | IA | ⏳ Pendiente | T-036 | - | space-bunny |
| T-046 | Cache de respuestas frecuentes (sólo lectura, TTL 1 h) | IA | ⏳ Pendiente | - | - | deepseek-v4.1-flash |
| T-047 | Code review automático (tool `code_review`) + tests | IA | ⏳ Pendiente | T-036 | - | glm-5.3-flash |
| T-048 | Tests del bucle del agente (regresión del loop y del output) | IA | ⏳ Pendiente | T-036 | - | big-pickle |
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
| T-049 | `ai/backend.py`: contrato `Backend`, `LiteLLMBackend` y factory lazy en `ai/client.py` | IA | ⏳ Pendiente | - | T-050, T-051, T-056 | nemotron-3-ultra |
| T-050 | `OpenCodeBackend` sobre ACP real (JSON-RPC por líneas, `cwd` absoluto, permisos, `session/update`) | IA | ⏳ Pendiente | T-049 | T-052, T-054, T-056 | nemotron-3-ultra |
| T-051 | Selector de backend en `SettingsPanel` (`AI_BACKEND`) + evento `AI_BACKEND_CHANGED` + fallback | IA | ⏳ Pendiente | T-049 | - | space-bunny |
| T-052 | `ai/opencode_catalog.py`: skills/comandos de `.opencode/` y `~/.config/opencode/`, selección manual y recarga | IA | ⏳ Pendiente | T-050 | T-053 | deepseek-v4.1-flash |
| T-053 | Auto-inyección de skills (`AI_SKILLS_AUTO=true`, aviso visible, máx. 1-2) | IA | ⏳ Pendiente | T-052 | - | glm-5.3-flash |
| T-054 | Serialización por sesión ACP (lock/queue local, sin cola global) | IA | ⏳ Pendiente | T-050 | T-056 | deepseek-v4.1-flash |
| T-055 | `ai/model_catalog.py`: modelos locales de LiteLLM + listado vivo, y exponer `GROQ_API_KEY` | IA | ⏳ Pendiente | - | T-056 | deepseek-v4.1-flash |
| T-056 | Tests de contrato e integración de los backends y del catálogo | IA | ⏳ Pendiente | T-049, T-050, T-052, T-054, T-055 | - | big-pickle |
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
| T-061 | `ai/sdd_catalog.py`: descubrir defaults + overrides, validar metadatos e inyectar 1-2 skills al prompt con aviso (T-H107) | IA | ⏳ Pendiente | T-060 | T-063 | deepseek-v4.1-flash |
| T-062 | Plan visible obligatorio: crear/actualizar `.nano/agent_task.md` con partes, métodos, herramientas y estados `[ ]/[-]/[x]`; abrirlo en el editor y actualizarlo tras cada acción | IA | ⏳ Pendiente | T-060 | T-063 | glm-5.3-flash |
| T-063 | UI para listar, activar, editar y restaurar skills/comandos/agentes del workspace | IA | ⏳ Pendiente | T-060, T-061, T-062 | - | space-bunny |
