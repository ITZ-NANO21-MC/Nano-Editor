# TAREAS IA - NanoEditor (Fase 3)

> 56 tareas IA: 40 ejecutables · 8 bloqueadas por decisiones humanas · 8 propuestas de Fase 4 · 24 completadas (Partes 1 y 2).
> 4 partes de 12 tareas + bloque de propuestas de Fase 4. Tabla maestra: `.tasks/TASKS.md` · Tareas humanas: `.tasks/HUMAN_TASKS.md`.

## Pendientes

### Parte 1 — Cierre del debugger + base del runner de tests (12/12 ✅)

- [x] **T-001**: Botón "Recargar configuraciones" de `launch.json` en el panel de debug (depende de: -)
- [x] **T-002**: "Run" ejecuta la entrada de la configuración seleccionada (depende de: T-001)
- [x] **T-003**: Breakpoints con ruta completa en tooltip (depende de: -)
- [x] **T-004**: Selector de scope locals/globals en el inspector de variables (depende de: -)
- [x] **T-005**: Watch expressions en el frame pausado (depende de: T-004)
- [x] **T-006**: Popup de valores largos con wrap (depende de: -)
- [x] **T-007**: Argumentos de cada frame en el call stack (depende de: -)
- [x] **T-008**: Comandos pdb manuales en la consola de debugging (depende de: -)
- [x] **T-009**: Conversión de iconos a `CTkImage` (PIL) + soporte HiDPI (depende de: -)
- [x] **T-010**: Tests de regresión de las mejoras UX del debugger (depende de: T-001…T-009)
- [x] **T-028**: `core/testing/test_runner.py` — discovery y ejecución en hilo (depende de: -)
- [x] **T-029**: Modelo de resultados de test (depende de: T-028)

### Parte 2 — Extensibilidad (plugins) + Test Explorer y cobertura (12/12 ✅)

- [x] **T-011**: `plugins/plugin_api.py` — API pública de plugins (depende de: -)
- [x] **T-012**: `plugins/plugin_manager.py` — discovery y carga/descarga (depende de: T-011)
- [x] **T-013**: Registro de comandos de plugins en la UI (depende de: T-011)
- [x] **T-014**: Hot-reload de plugins (depende de: T-012)
- [x] **T-015**: Dependencias y conflictos entre plugins (depende de: T-011, T-012)
- [x] **T-016**: `ui/extensions_panel.py` (depende de: T-012, T-013)
- [x] **T-017**: Import de themes VSCode y aplicación en runtime (depende de: T-012)
- [x] **T-020**: Tests del núcleo del sistema de plugins (depende de: T-012, T-014, T-015, T-016, T-017)
- [x] **T-030**: `ui/test_explorer.py` — árbol de tests y resultados en vivo (depende de: T-028, T-029)
- [x] **T-031**: Integración de `coverage.py` (depende de: T-028)
- [x] **T-032**: Visualización de cobertura en el editor (depende de: T-031)
- [x] **T-033**: Tests de integración/E2E del runner (depende de: T-028, T-029)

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

### Propuestas de Fase 4 — backend OpenCode / skills / modelos (8)

> Volcadas desde `/sdcard/Documents/Inf_repair/PLAN_TAREAS_PROPUESTAS.md`. LiteLLM sigue siendo el backend por defecto.

- [ ] **T-049**: `ai/backend.py` — contrato `Backend`, `LiteLLMBackend` y factory lazy (depende de: -)
- [ ] **T-050**: `OpenCodeBackend` sobre ACP real (depende de: T-049, T-H109)
- [ ] **T-051**: Selector de backend en `SettingsPanel` + evento `AI_BACKEND_CHANGED` (depende de: T-049, T-H109)
- [ ] **T-052**: `ai/opencode_catalog.py` — skills/comandos y selección manual (depende de: T-050)
- [ ] **T-053**: Auto-inyección opt-in de skills (depende de: T-052, T-H110)
- [ ] **T-054**: Serialización por sesión ACP (depende de: T-050)
- [ ] **T-055**: `ai/model_catalog.py` — modelos locales + listado vivo + `GROQ_API_KEY` (depende de: -)
- [ ] **T-056**: Tests de contrato e integración de backends y catálogos (depende de: T-049, T-050, T-052, T-054, T-055)

## Bloqueadas

- [ ] **T-018**: Sandboxing de plugins — bloqueada por **T-H102** (política de sandboxing)
- [ ] **T-019**: Cliente de marketplace — bloqueada por **T-H105** (endpoint/índice u omitir)
- [ ] **T-026**: Generación de snippets con IA — bloqueada por **T-H107** (revisión de prompts)
- [ ] **T-037**: Tool `search_web` — bloqueada por **T-H103** (proveedor + API key)
- [ ] **T-040**: Tool `browser_action` — bloqueada por **T-H104** (decisión de alcance)
- [ ] **T-041**: Bucle CoT — bloqueada por **T-H107** (revisión de prompts)
- [ ] **T-046**: Cache de respuestas — bloqueada por **T-H108** (política de cache)
- [ ] **T-047**: Code review automático — bloqueada por **T-H107** (revisión de prompts)
- [ ] **T-050**: `OpenCodeBackend` — bloqueada por **T-H109** (backend por defecto y credenciales)
- [ ] **T-051**: Selector de backend en la GUI — bloqueada por **T-H109**
- [ ] **T-053**: Auto-inyección de skills — bloqueada por **T-H110** (política por defecto)

> 11 bloqueadas: 8 en la Parte 4 y 3 en las propuestas de Fase 4. Las 40 tareas de las Partes 1-3 (y las 4 ejecutables de la Parte 4) no dependen de ninguna decisión humana.

## Completadas

- [x] **Parte 1 (12 tareas)**: T-001…T-010, T-028, T-029 — ver `.tasks/TASKS.md`.

## Descartadas

_(ninguna en Fase 3; T-014 y T-015 fueron descartadas en Fase 2 — ver `.tasks/TASKS_FASE2.md`)_
