# TAREAS DEL PROYECTO - NanoEditor (Fase 3)

> Fase 3: **Extensibilidad, Snippets, Testing e IA** — planificada el 2026-10-21.
> 56 tareas: **48 IA** (40 ejecutables + 8 bloqueadas por decisiones humanas) + **8 humanas**.
> Divisible en **4 partes** de 12 tareas. Fase 2 (cerrada) archivada en `.tasks/TASKS_FASE2.md`.

## 🧩 Partes de ejecución

| Parte | Enfoque | Tareas | Ejecutables | Bloqueadas |
| :--- | :--- | :--- | :--- | :--- |
| 1 | Cierre del debugger + base del runner de tests | T-001 … T-010, T-028, T-029 | 12 | 0 |
| 2 | Extensibilidad (plugins) + Test Explorer y cobertura | T-011 … T-017, T-020, T-030 … T-033 | 12 | 0 |
| 3 | Snippets + performance + bucle del agente | T-021 … T-025, T-027, T-034 … T-036, T-039, T-042, T-043 | 12 | 0 |
| 4 | Features avanzadas de IA y plugins (requieren decisiones humanas) | T-018, T-019, T-026, T-037, T-038, T-040, T-041, T-044 … T-048 | 4 | 8 |

| ID | Tarea | Dueño | Estado | Depende de | Bloquea a | Modelo sugerido |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| T-001 | Botón "Recargar configuraciones" de `launch.json` en el panel de debug | IA | ⏳ Pendiente | - | T-002 | mimo-v2.6-flash |
| T-002 | "Run" ejecuta la entrada de la configuración seleccionada | IA | ⏳ Pendiente | T-001 | T-010 | mimo-v2.6-flash |
| T-003 | Breakpoints: ruta completa en tooltip para desambiguar homónimos | IA | ⏳ Pendiente | - | T-010 | mimo-v2.6-flash |
| T-004 | Selector de scope (locals/globals) en el inspector de variables | IA | ⏳ Pendiente | - | T-005, T-010 | deepseek-v4.1-flash |
| T-005 | Watch expressions: evaluación de expresiones en el frame pausado | IA | ⏳ Pendiente | T-004 | T-010 | glm-5.3-flash |
| T-006 | Popup de valores largos (valor completo con wrap) | IA | ⏳ Pendiente | - | T-010 | space-bunny |
| T-007 | Mostrar argumentos de cada frame en el call stack | IA | ⏳ Pendiente | - | T-010 | deepseek-v4.1-flash |
| T-008 | Entrada de comandos pdb manuales en la consola de debugging | IA | ⏳ Pendiente | - | T-010 | space-bunny |
| T-009 | Iconos: `tksvg.SvgImage` → `CTkImage` (PIL) + soporte HiDPI | IA | ⏳ Pendiente | - | T-010 | deepseek-v4.1-flash |
| T-010 | Tests de regresión de las mejoras UX del debugger | IA | ⏳ Pendiente | T-001, T-002, T-003, T-004, T-005, T-006, T-007, T-008, T-009 | - | big-pickle |
| T-011 | `plugins/plugin_api.py`: API pública (comandos, hooks, providers) | IA | ⏳ Pendiente | - | T-012, T-013, T-015 | nemotron-3-ultra |
| T-012 | `plugins/plugin_manager.py`: discovery y carga/descarga de plugins | IA | ⏳ Pendiente | T-011 | T-014, T-015, T-016, T-017, T-018, T-019, T-020 | deepseek-v4.1-flash |
| T-013 | Registro de comandos de plugins en la UI (menú / barra) | IA | ⏳ Pendiente | T-011 | T-016 | space-bunny |
| T-014 | Hot-reload: detección de cambios en los ficheros del plugin | IA | ⏳ Pendiente | T-012 | T-020 | deepseek-v4.1-flash |
| T-015 | Resolución de dependencias entre plugins y detección de conflictos | IA | ⏳ Pendiente | T-011, T-012 | T-020 | nemotron-3-ultra |
| T-016 | `ui/extensions_panel.py`: listar, activar/desactivar y detalles | IA | ⏳ Pendiente | T-012, T-013 | T-020 | space-bunny |
| T-017 | Temas de terceros: import de `.json` de VSCode y aplicación en runtime | IA | ⏳ Pendiente | T-012 | T-020 | deepseek-v4.1-flash |
| T-018 | Sandboxing de plugins (fs, subprocess, red) + tests | IA | ⏳ Pendiente | T-012, T-H102 | - | nemotron-3-ultra |
| T-019 | Cliente de marketplace: descarga e instalación de extensiones + tests | IA | ⏳ Pendiente | T-012, T-H105 | - | glm-5.3-flash |
| T-020 | Tests del núcleo del sistema de plugins (unit + integración) | IA | ⏳ Pendiente | T-012, T-014, T-015, T-016, T-017 | - | deepseek-v4.1-flash |
| T-021 | `core/snippets/snippet_manager.py`: motor de parsing (`$1`, `${1:default}`) | IA | ⏳ Pendiente | - | T-022, T-023, T-024, T-025, T-026 | deepseek-v4.1-flash |
| T-022 | Biblioteca de snippets por lenguaje (ficheros JSON) | IA | ⏳ Pendiente | T-021 | T-024, T-025 | mimo-v2.6-flash |
| T-023 | Variables contextuales de snippet (`TM_FILENAME`, clase, función) | IA | ⏳ Pendiente | T-021 | T-025 | deepseek-v4.1-flash |
| T-024 | Import de snippets de VSCode (`.code-snippets`) | IA | ⏳ Pendiente | T-021, T-022 | T-027 | deepseek-v4.1-flash |
| T-025 | UI: popup de sugerencias de snippets e inserción con placeholders | IA | ⏳ Pendiente | T-021, T-022, T-023 | T-027 | space-bunny |
| T-026 | Generación de snippets con IA (tool `create_snippet`) + tests | IA | ⏳ Pendiente | T-021, T-H107 | - | glm-5.3-flash |
| T-027 | Tests de snippets (motor, variables, import, biblioteca) | IA | ⏳ Pendiente | T-021, T-022, T-023, T-024, T-025 | - | deepseek-v4.1-flash |
| T-028 | `core/testing/test_runner.py`: discovery (pytest) y ejecución en hilo | IA | ⏳ Pendiente | - | T-029, T-030, T-031, T-033 | deepseek-v4.1-flash |
| T-029 | Modelo de resultados de test (estado, duración, traceback) | IA | ⏳ Pendiente | T-028 | T-030, T-035 | deepseek-v4.1-flash |
| T-030 | `ui/test_explorer.py`: árbol de tests y resultados en vivo | IA | ⏳ Pendiente | T-028, T-029 | T-035 | space-bunny |
| T-031 | Integración de `coverage.py` y lectura de los datos de cobertura | IA | ⏳ Pendiente | T-028 | T-032 | deepseek-v4.1-flash |
| T-032 | Visualización de cobertura en el editor (líneas cubiertas por fichero) | IA | ⏳ Pendiente | T-031 | - | space-bunny |
| T-033 | Tests de integración/E2E del runner de tests | IA | ⏳ Pendiente | T-028, T-029 | - | deepseek-v4.1-flash |
| T-034 | Tests de performance (arranque, highlight, ficheros grandes) | IA | ⏳ Pendiente | - | - | mimo-v2.6-flash |
| T-035 | Persistencia del histórico de ejecuciones y configuración del runner | IA | ⏳ Pendiente | T-029, T-030 | - | deepseek-v4.1-flash |
| T-036 | Bucle de `tool_calls` hasta cumplir el objetivo (sin depender de plan externo) | IA | ⏳ Pendiente | - | T-041, T-042, T-044, T-045, T-047, T-048 | nemotron-3-ultra |
| T-037 | Tool `search_web` (proveedor externo) + tests | IA | ⏳ Pendiente | T-H103 | - | glm-5.3-flash |
| T-038 | Tool `read_url_content` + tests | IA | ⏳ Pendiente | - | - | deepseek-v4.1-flash |
| T-039 | Tool `notify_user` (notificación no bloqueante en la UI) + tests | IA | ⏳ Pendiente | - | - | mimo-v2.6-flash |
| T-040 | Tool `browser_action` (Playwright) + tests | IA | ⏳ Pendiente | T-H104 | - | glm-5.3-flash |
| T-041 | Bucle CoT explícito ("Thinking") con streaming visible | IA | ⏳ Pendiente | T-036, T-H107 | - | glm-5.3-flash |
| T-042 | Auto-Bug Detection: análisis de fallos de terminal | IA | ⏳ Pendiente | T-036 | T-043 | glm-5.3-flash |
| T-043 | Explicación dinámica de errores de terminal | IA | ⏳ Pendiente | T-042 | - | deepseek-v4.1-flash |
| T-044 | Panel de Progreso Agéntico (task boundaries) en `ui/agent_panel.py` | IA | ⏳ Pendiente | T-036 | - | big-pickle |
| T-045 | Visor de artefactos (`implementation_plan.md`, `walkthrough.md`) | IA | ⏳ Pendiente | T-036 | - | space-bunny |
| T-046 | Cache de respuestas frecuentes (contenido y TTL) | IA | ⏳ Pendiente | T-H108 | - | deepseek-v4.1-flash |
| T-047 | Code review automático (tool `code_review`) + tests | IA | ⏳ Pendiente | T-036, T-H107 | - | glm-5.3-flash |
| T-048 | Tests del bucle del agente (regresión del loop y del output) | IA | ⏳ Pendiente | T-036 | - | big-pickle |
| T-H101 | Aprobar el orden/prioridad de los módulos de la Fase 3 | Humano | ⏳ Pendiente | - | T-001 (arranque de fase) | - |
| T-H102 | Aprobar la política de sandboxing de plugins (superficie de API permitida) | Humano | ⏳ Pendiente | - | T-018 | - |
| T-H103 | Elegir proveedor de búsqueda web y configurar su API key | Humano | ⏳ Pendiente | - | T-037 | - |
| T-H104 | Decidir si `browser_action` (Playwright) entra en el alcance | Humano | ⏳ Pendiente | - | T-040 | - |
| T-H105 | Definir el endpoint/índice del marketplace u omitir el marketplace | Humano | ⏳ Pendiente | - | T-019 | - |
| T-H106 | Revisión UX de Extensions / Snippets / Test Explorer | Humano | ⏳ Pendiente | - | cierre de fase | - |
| T-H107 | Revisión de prompts de IA y de los datos enviados a terceros | Humano | ⏳ Pendiente | - | T-026, T-041, T-047 | - |
| T-H108 | Política de cache (qué se cachea, TTL, privacidad) | Humano | ⏳ Pendiente | - | T-046 | - |
