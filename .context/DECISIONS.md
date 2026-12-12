# DECISIONS - NanoEditor

> Registro de Decisiones de Arquitectura (ADR). Añadir una entrada por cada decisión relevante.
> Última actualización: 2026-12-01

## Formato ADR

```
## ADR-XXX: [Título corto de la decisión]

- **Fecha:** YYYY-MM-DD
- **Estado:** Propuesta | Aceptada | Rechazada | Reemplazada por ADR-YYY
- **Contexto:** ¿Cuál es el problema o situación que motiva la decisión?
- **Decisión:** ¿Qué se decidió hacer?
- **Justificación:** ¿Por qué esta opción y no otra?
- **Consecuencias:** Implicaciones positivas y negativas.
- **Alternativas consideradas:** Otras opciones evaluadas.
```

## Ejemplo

## ADR-000: Adopción de la metodología SDD

- **Fecha:** 2026-10-15
- **Estado:** Aceptada
- **Contexto:** El proyecto NanoEditor contaba con documentación dispersa en `Docs/` (antes `Informacion/`) y sin archivos de contexto unificados para trabajo asistido por IA.
- **Decisión:** Adoptar la metodología SDD mediante `/adopt`, generando `.context/` y `.prompts/`.
- **Justificación:** Centraliza el contexto del proyecto, facilita la planificación por fases y estandariza el flujo con agentes de IA.
- **Consecuencias:**
  - (+) Contexto unificado y trazabilidad de decisiones.
  - (−) Requiere disciplina de mantenimiento de `STATE.md` y `DECISIONS.md`.
- **Alternativas consideradas:** Mantener la documentación dispersa existente.

---

## ADR-001: Arquitectura modular por clusters

- **Fecha:** 2026-02 (registro retroactivo 2026-10-15)
- **Estado:** Aceptada
- **Contexto:** Base de código plana con dependencias circulares que dificultaba el mantenimiento.
- **Decisión:** Reestructurar en clusters funcionales (`core`, `ai`, `ui`, `terminal`, `navigation`) con imports absolutos.
- **Justificación:** Escalabilidad, testeabilidad y eliminación de dependencias circulares.
- **Consecuencias:**
  - (+) Mejor organización y navegabilidad.
  - (−) Esfuerzo de migración (ya completado en v4.0).
- **Alternativas consideradas:** Mantener estructura plana.

---

## ADR-002: Consolidación documental (rename `Informacion/` → `Docs/`)

- **Fecha:** 2026-10-15
- **Estado:** Aceptada
- **Contexto:** La carpeta `Informacion/` contenía 45 `.md` de tres generaciones (v2.x, v3.0/v3.9, v4.0) con mucha duplicación; varias funcionalidades futuras solo existían ahí y no en `.context/`.
- **Decisión:**
  1. Renombrar `Informacion/` → `Docs/`.
  2. Migrar el backlog de funcionalidades pendientes a `.context/ROADMAP.md` (fuente de verdad).
  3. Conservar como referencia histórica; purgar tras migrar (decisión posterior).
- **Justificación:** Unificar la fuente de verdad del backlog en `.context/`, evitar divergencia y ordenar la documentación.
- **Consecuencias:**
  - (+) Backlog centralizado y trazable; documentación organizada.
  - (−) Requiere actualizar referencias y revisar estado real (los docs tienen contradicciones, p. ej. plugins "✅" vs "no implementado").
- **Alternativas consideradas:** Mantener `Informacion/` como fuente de backlog (rechazada: duplicaría el roadmap).

---

## ADR-003: Estandarización de variables de entorno (`.env`)

- **Fecha:** 2026-10-18
- **Estado:** Aceptada
- **Contexto:** `.env.example` declaraba 13 variables, pero el código solo lee **7**. El resto (`EDITOR_THEME`, `EDITOR_FONT_SIZE`, `EDITOR_FONT_FAMILY`, `AI_MAX_TOKENS`, `AUTOCOMPLETE_ENABLED`, `AUTOCOMPLETE_DELAY`, `SYNTAX_HIGHLIGHT_ENABLED`, `SYNTAX_HIGHLIGHT_STYLE`) no se usa en ningún módulo (el tema se gestiona por `customtkinter`, no por `.env`). Además, el proveedor **Groq funciona vía LiteLLM** pero `ai/client.py` no expone `GROQ_API_KEY`.
- **Decisión:** Reescribir `.env.example` como plantilla mínima con solo las variables reales, documentando el formato `AI_MODEL=<proveedor>/<modelo>` (LiteLLM).
- **Variables realmente soportadas:**

  | Variable | Propósito | Por defecto |
  | :--- | :--- | :--- |
  | `GEMINI_API_KEY` | Clave API de Gemini | — |
  | `OPENAI_API_KEY` | Clave API de OpenAI | — |
  | `ANTHROPIC_API_KEY` | Clave API de Anthropic | — |
  | `DEEPSEEK_API_KEY` | Clave API de DeepSeek | — |
  | `AI_MODEL` | Modelo a usar (`proveedor/modelo`) | `gemini/gemini-2.0-flash` |
  | `AI_TIMEOUT` | Timeout de peticiones IA (s) | `60` |
  | `AI_CONTEXT_TOKEN_LIMIT` | Tokens máx. de contexto de proyecto | `8000` |

- **Justificación:** Evitar una plantilla engañosa y alinear la documentación con el comportamiento real del código.
- **Consecuencias:**
  - (+) Plantilla fiel, menos confusión; queda claro el formato multi-proveedor.
  - (−) `GROQ_API_KEY` sigue sin exponerse explícitamente (pendiente).
- **Alternativas consideradas:** Mantener la plantilla extensa (rechazada). Añadir Groq ahora (posible tarea futura: exponer `GROQ_API_KEY` en `ai/client.py` y en la plantilla).

---

## ADR-004: Sistema de plugins por workspace sin dependencias externas

- **Fecha:** 2026-12-01
- **Estado:** Aceptada
- **Contexto:** La Fase 3 Parte 2 requería extensibilidad, hot-reload, dependencias entre plugins e importación de temas de VSCode. El repositorio no tenía sistema de plugins y existía la opción de usar librerías de terceros.
- **Decisión:**
  1. Definir una API propia en `plugins/plugin_api.py` (`Plugin`, `PluginMetadata`, `PluginContext`) sin dependencias externas.
  2. Descubrir plugins como ficheros `.py` en `<workspace>/.nano/plugins/` mediante `PluginManager` (`plugins/plugin_manager.py`), con detección de cambios por `mtime`/`size`.
  3. Persistir el estado activo/inactivo en `<workspace>/.nano/plugins.json`.
  4. Publicar eventos de ciclo de vida en `event_bus.py` y reflejar los comandos activos en el menú **Plugins**.
  5. Mantener `hooks()`/`providers()` como registro consultable, sin disparo automático por parte de la app; la reacción a eventos se hace vía `context.event_bus`.
  6. Limitar el importador de temas de VSCode a cinco claves de `colors`, de las cuales cuatro se aplican en caliente (editor, cursor y barra de estado).
  7. No incluir sandbox ni marketplace en esta entrega (T-018 y T-019 siguen pendientes de decisiones humanas).
- **Justificación:** Yapsy está sin mantenimiento (última versión 2019) y añadiría una dependencia innecesaria. El directorio por workspace evita cargar extensiones globales no deseadas, y el `EventBus` ya es el mecanismo de desacoplamiento del proyecto.
- **Consecuencias:**
  - (+) API mínima y auditable, sin dependencias nuevas; plugins aislados por workspace; recarga en caliente y orden de activación por dependencias.
  - (−) Los plugins se ejecutan como código Python de confianza (sin sandbox); el tema importado no se persiste ni cubre token colors; el manager queda ligado al workspace inicial hasta reiniciar.
- **Alternativas consideradas:** Yapsy (descartada por falta de mantenimiento), `entry_points` globales (descartada: no son por workspace), marketplace remoto (pospuesto a T-019).

---

## ADR-005: Resolución de decisiones humanas de la Fase 3

- **Fecha:** 2026-12-01
- **Estado:** Aceptada
- **Contexto:** Quedaban 10 decisiones humanas (T-H101…T-H110) que bloqueaban tareas de la Parte 4 y del bloque de propuestas OpenCode. Se resolvieron mediante menú interactivo.
- **Decisión:**

  | ID | Decisión | Impacto |
  | :--- | :--- | :--- |
  | T-H101 | Confirmado el orden snippets → performance/runner → agente | Arranca la Parte 3 |
  | T-H102 | Plugins con acceso de **sólo lectura** al workspace; sin escritura, `subprocess` ni red; ejecución en proceso | Define T-018 |
  | T-H103 | Proveedor de búsqueda web: **Tavily**, clave en `SEARCH_API_KEY` | Define T-037 |
  | T-H107 | Envío a terceros con **contexto mínimo** y sin secretos; prompts revisados antes de aprobarse | Define T-026, T-041, T-047; registrado en `PATTERNS.md` |
  | T-H104 | **Sin Playwright**; sólo `search_web` + `read_url_content` | T-040 se descarta |
  | T-H105 | **Instalación local** de plugins; sin marketplace remoto | T-019 se descarta |
  | T-H106 | Checklist UX + validación automatizada bajo X11 virtual al cerrar la fase | Define el cierre de fase |
  | T-H108 | Caché IA sólo de consultas de lectura sin secretos, **en memoria y TTL 1 h** | Define T-046 |
  | T-H109 | OpenCode **opcional**; `AI_BACKEND=litellm` por defecto; credenciales vía `opencode auth login` | Define T-050/T-051 |
  | T-H110 | Auto-inyección de skills **activada con aviso**, máx. 1-2 skills | Define T-053 |

- **Justificación:** Desbloquear la ejecución de la Parte 3 y dejar la Parte 4 y las propuestas listas para implementar sin esperar más aprobaciones; minimizar la superficie de riesgo (plugins de sólo lectura, contexto mínimo a terceros, caché sin secretos).
- **Consecuencias:**
  - (+) 0 tareas IA bloqueadas por decisiones humanas; 10 tareas humanas completadas.
  - (−) T-019 y T-040 quedan fuera de alcance; el sandbox de T-018 será restrictivo; la caché de T-046 no persiste entre sesiones.
- **Alternativas consideradas:** Para T-H102, permitir escritura/subprocess o aislar en subproceso (rechazado: mayor superficie de riesgo). Para T-H103, Brave y Serper (rechazados por preferencia de resultados/cuota). Para T-H104, incluir Playwright (rechazado por ~300 MB de navegadores). Para T-H105, índice propio o marketplace público (rechazados). Para T-H109, OpenCode por defecto (rechazado: LiteLLM sigue siendo el default). Para T-H110, auto-inyección sin límite o desactivada (se eligió activada con aviso).

---

## ADR-006: Doble backend de IA, puente CLI y MCP para NanoEditor

- **Fecha:** 2026-12-11
- **Estado:** Aceptada e implementada (2026-12-11/12; T-064…T-074 completadas y pusheadas). Quedan mejoras derivadas registradas como T-075 (MCP automático) y T-076 (SDK opcional en requisitos).
- **Contexto:** El backend `opencode` sobre ACP no es fiable en este entorno (`models.dev` agota el timeout de 10 s → `ServiceUnavailableError` → fallback a LiteLLM). OpenCode tiene tools, skills, comandos y subagentes propios; LiteLLM no tiene tools y depende del catálogo de NanoEditor. El usuario quiere: (a) usar el modelo/proveedor elegido en el desplegable para Explain/Fix/Docstring/Translate/Optimize, autocompletado y generador de snippets cuando el backend sea OpenCode; (b) mantener el Nano-Agent con el modelo configurado de OpenCode y sus propias metodologías; (c) usar las tools de NanoEditor desde una sesión interactiva de OpenCode en un panel separado; (d) un contrato reutilizable para otras CLIs (p. ej. `agy`).

- **Decisión:**
  1. Mantener el contrato `Backend` (`ai/backend.py`) como única abstracción de modelos.
  2. Separar dos clientes: **primario** (Nano-Agent, con `AI_BACKEND`) y **de asistencia** (funciones de texto, con el modelo elegido en el desplegable).
  3. Si `AI_BACKEND == litellm`, el cliente de asistencia es LiteLLM con `AI_MODEL` (comportamiento actual).
  4. Si `AI_BACKEND == opencode`, el cliente de asistencia es **`opencode-cli`**: un adaptador que ejecuta `opencode run --format json --model <OPENCODE_MODEL> --session <id>` por subproceso y parsea el JSONL. El Nano-Agent sigue usando ACP con el modelo global de OpenCode.
  5. Cadena de fallback para OpenCode: `ACP → opencode-cli → opencode-sdk → litellm`, con `opencode-python-sdk` como dependencia **opcional**.
  6. El desplegable de OpenCode mostrará **todos** los proveedores/modelos: unión de `opencode models` (proveedores conectados) y `https://opencode.ai/inference/v1/models` (119 modelos de Console bajo `opencode`).
  7. El catálogo de LiteLLM se guarda en `.nano/model_catalog.json` al pulsar **🔄 Refrescar modelos**; en arranques posteriores se lee desde ese JSON.
  8. Metodología por backend: con LiteLLM se inyecta el bundle SDD de NanoEditor (`ai/sdd_catalog.py`); con OpenCode se inyecta `OpenCodeCatalog.prompt_prefix()` y **no** el bundle SDD, para evitar instrucciones duplicadas.
  9. Exponer las tools de NanoEditor a OpenCode mediante un **servidor MCP local** (`ai/nano_mcp_server.py`) con `tools/list` y `tools/call`, aprobación vía `EventBus` para tools mutantes y `ToolRegistry.execute_tool()` para la ejecución.
  10. Generalizar el panel Gemini como **panel de sesión IA** con modo *OpenCode interactivo* (PTY propio), manteniendo separada la terminal de comandos del editor.
  11. No modificar `~/.config/opencode/opencode.json`: la configuración de cada sesión se pasa por `OPENCODE_CONFIG_CONTENT`/banderas.
  12. **Selección de backend por función** (2026-12-12): `AGENT_BACKEND`, `ASSISTANT_BACKEND`, `TERMINAL_BACKEND`, `AUTOCOMPLETE_BACKEND` y `SNIPPET_BACKEND`, con valor *(global)* para usar `AI_BACKEND`. Cada función usa su propia clave al construir el cliente.
  13. **Familia OpenCode única** (2026-12-12): `opencode`, `opencode-cli` y `opencode-sdk` comparten `OPENCODE_MODEL`; el catálogo de Console se agrupa por familia (Anthropic, OpenAI, Google, Qwen, DeepSeek, opencode, …) pero conserva los IDs reales `opencode/<modelo>` para la CLI.
  14. **Console con cuenta personal** (2026-12-12): el listado de `https://opencode.ai/inference/v1/models` usa la cuenta de OpenCode Console del usuario y la cabecera `User-Agent: NanoEditor/4.0`; no depende de `OPENCODE_API_KEY`. Los IDs inválidos se corrigen tomando el modelo completo devuelto por `opencode models`.

- **Justificación:** Separa responsabilidades sin romper el contrato existente; permite usar modelos free de OpenCode con la cuenta personal del usuario en tareas de texto; conserva las tools y la metodología de NanoEditor cuando el backend es LiteLLM; y hace que OpenCode use las suyas propias más las de NanoEditor vía MCP, sin sustituir ACP ni dependencias obligatorias nuevas.

- **Consecuencias:**
  - (+) Cumple el reparto pedido; catálogos completos; fallback robusto; terminal de OpenCode aislada del editor.
  - (−) Más superficie (CLI, MCP, SDK opcional); el autocompletado por CLI necesita reutilizar `--session` por latencia; el soporte de MCP depende de que la otra CLI lo implemente.

- **Alternativas consideradas:** SDK único (rechazado: no permite usar las tools de NanoEditor ni CLIs arbitrarias); parsear prosa sin `--format json` (rechazado: frágil); modificar la config global de OpenCode (rechazado por el incidente previo); inyectar el bundle SDD en ambos backends (rechazado: duplicidad).

- **Tareas derivadas:** T-064 … T-074 ejecutadas; T-075 (inyección automática de `mcp.servers.nanoeditor` y `mcpServers` en ACP) y T-076 (requisitos opcionales) pendientes. Diseño: `Docs/specs/2026-12-11-ai-backend-routing-design.md`. Plan: `Docs/plans/2026-12-11-ai-backend-routing.md`. Nota: el servidor MCP (`ai/nano_mcp_server.py`) y `AISessionPanel.configure_opencode(config_content=...)` existen, pero aún no hay llamada que inyecte la configuración ni se envían servidores en `session/new`.
