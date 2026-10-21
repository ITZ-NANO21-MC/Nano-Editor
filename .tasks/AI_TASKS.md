# TAREAS IA - NanoEditor (Fase 3)

> 48 tareas IA: 40 ejecutables · 8 bloqueadas por decisiones humanas · 0 completadas.
> 4 partes de 12 tareas. Tabla maestra: `.tasks/TASKS.md` · Tareas humanas: `.tasks/HUMAN_TASKS.md`.

## Pendientes

### Parte 1 — Cierre del debugger + base del runner de tests (12)

- [ ] **T-001**: Botón "Recargar configuraciones" de `launch.json` en el panel de debug (depende de: -)
- [ ] **T-002**: "Run" ejecuta la entrada de la configuración seleccionada (depende de: T-001)
- [ ] **T-003**: Breakpoints con ruta completa en tooltip (depende de: -)
- [ ] **T-004**: Selector de scope locals/globals en el inspector de variables (depende de: -)
- [ ] **T-005**: Watch expressions en el frame pausado (depende de: T-004)
- [ ] **T-006**: Popup de valores largos con wrap (depende de: -)
- [ ] **T-007**: Argumentos de cada frame en el call stack (depende de: -)
- [ ] **T-008**: Comandos pdb manuales en la consola de debugging (depende de: -)
- [ ] **T-009**: Conversión de iconos a `CTkImage` (PIL) + soporte HiDPI (depende de: -)
- [ ] **T-010**: Tests de regresión de las mejoras UX del debugger (depende de: T-001…T-009)
- [ ] **T-028**: `core/testing/test_runner.py` — discovery y ejecución en hilo (depende de: -)
- [ ] **T-029**: Modelo de resultados de test (depende de: T-028)

### Parte 2 — Extensibilidad (plugins) + Test Explorer y cobertura (12)

- [ ] **T-011**: `plugins/plugin_api.py` — API pública de plugins (depende de: -)
- [ ] **T-012**: `plugins/plugin_manager.py` — discovery y carga/descarga (depende de: T-011)
- [ ] **T-013**: Registro de comandos de plugins en la UI (depende de: T-011)
- [ ] **T-014**: Hot-reload de plugins (depende de: T-012)
- [ ] **T-015**: Dependencias y conflictos entre plugins (depende de: T-011, T-012)
- [ ] **T-016**: `ui/extensions_panel.py` (depende de: T-012, T-013)
- [ ] **T-017**: Import de themes VSCode y aplicación en runtime (depende de: T-012)
- [ ] **T-020**: Tests del núcleo del sistema de plugins (depende de: T-012, T-014, T-015, T-016, T-017)
- [ ] **T-030**: `ui/test_explorer.py` — árbol de tests y resultados en vivo (depende de: T-028, T-029)
- [ ] **T-031**: Integración de `coverage.py` (depende de: T-028)
- [ ] **T-032**: Visualización de cobertura en el editor (depende de: T-031)
- [ ] **T-033**: Tests de integración/E2E del runner (depende de: T-028, T-029)

### Parte 3 — Snippets + performance + bucle del agente (12)

- [ ] **T-021**: `core/snippets/snippet_manager.py` — motor de parsing (depende de: -)
- [ ] **T-022**: Biblioteca de snippets por lenguaje (depende de: T-021)
- [ ] **T-023**: Variables contextuales de snippet (depende de: T-021)
- [ ] **T-024**: Import de snippets de VSCode (depende de: T-021, T-022)
- [ ] **T-025**: UI de inserción de snippets con placeholders (depende de: T-021, T-022, T-023)
- [ ] **T-027**: Tests de snippets (depende de: T-021, T-022, T-023, T-024, T-025)
- [ ] **T-034**: Tests de performance (depende de: -)
- [ ] **T-035**: Persistencia del histórico de ejecuciones (depende de: T-029, T-030)
- [ ] **T-036**: Bucle de `tool_calls` hasta cumplir el objetivo (depende de: -)
- [ ] **T-039**: Tool `notify_user` (depende de: -)
- [ ] **T-042**: Auto-Bug Detection (depende de: T-036)
- [ ] **T-043**: Explicación dinámica de errores de terminal (depende de: T-042)

### Parte 4 — Features avanzadas de IA y plugins (4 ejecutables + 8 bloqueadas)

- [ ] **T-018**: Sandboxing de plugins (fs, subprocess, red) + tests — **bloqueada por T-H102**
- [ ] **T-019**: Cliente de marketplace + tests — **bloqueada por T-H105**
- [ ] **T-026**: Generación de snippets con IA (tool `create_snippet`) + tests — **bloqueada por T-H107**
- [ ] **T-037**: Tool `search_web` + tests — **bloqueada por T-H103**
- [ ] **T-038**: Tool `read_url_content` + tests (depende de: -)
- [ ] **T-040**: Tool `browser_action` (Playwright) + tests — **bloqueada por T-H104**
- [ ] **T-041**: Bucle CoT explícito con streaming — **bloqueada por T-H107**
- [ ] **T-044**: Panel de Progreso Agéntico (depende de: T-036)
- [ ] **T-045**: Visor de artefactos (depende de: T-036)
- [ ] **T-046**: Cache de respuestas frecuentes — **bloqueada por T-H108**
- [ ] **T-047**: Code review automático (tool `code_review`) + tests — **bloqueada por T-H107**
- [ ] **T-048**: Tests del bucle del agente (depende de: T-036)

## Bloqueadas

- [ ] **T-018**: Sandboxing de plugins — bloqueada por **T-H102** (política de sandboxing)
- [ ] **T-019**: Cliente de marketplace — bloqueada por **T-H105** (endpoint/índice u omitir)
- [ ] **T-026**: Generación de snippets con IA — bloqueada por **T-H107** (revisión de prompts)
- [ ] **T-037**: Tool `search_web` — bloqueada por **T-H103** (proveedor + API key)
- [ ] **T-040**: Tool `browser_action` — bloqueada por **T-H104** (decisión de alcance)
- [ ] **T-041**: Bucle CoT — bloqueada por **T-H107** (revisión de prompts)
- [ ] **T-046**: Cache de respuestas — bloqueada por **T-H108** (política de cache)
- [ ] **T-047**: Code review automático — bloqueada por **T-H107** (revisión de prompts)

> Las 8 bloqueadas están todas en la **Parte 4**. Las 40 tareas de las Partes 1-3 (y las 4 ejecutables de la Parte 4) no dependen de ninguna decisión humana.

## Completadas

_(ninguna — Fase 3 recién planificada)_

## Descartadas

_(ninguna en Fase 3; T-014 y T-015 fueron descartadas en Fase 2 — ver `.tasks/TASKS_FASE2.md`)_
