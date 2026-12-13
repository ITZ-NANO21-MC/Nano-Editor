# Diseño: alineación metodológica, panel IA unificado e historial de conversaciones

**Fecha:** 2026-12-12
**Estado:** propuesto
**Origen:** adopción global de la metodología SDD + verificación express; reportes del usuario sobre nombres "Gemini", paneles duplicados y pérdida de conversaciones.

## Intención

Llevar a NanoEditor la misma metodología que ya se usa de forma global y en el repo `opencode-methodology`, unificar las dos superficies de chat en un solo panel con selector de backend, eliminar nombres engañosos y persistir el historial para poder continuar una conversación.

## Hallazgos verificados

| Problema | Evidencia |
|---|---|
| Bundle local desactualizado | `.opencode/` tiene 4 skills (`spec-driven-development`, `workflow-enforcer`, `test-master`, `code-reviewer`), 4 comandos (`plan`, `status`, `test`, `review`) y 1 agente (`sdd-agent`); le faltan `security-check` por riesgo, `task-coordinator`, `project-initializer`, `delivery-guard` y `/verify`, `/deliver`, `/flujo`, `/manual` |
| Catálogo SDD ya es extensible | `ai/sdd_catalog.py` descubre `skills/*/SKILL.md`, `commands/*.md` y `agents/*.md`; basta añadir archivos, sin cambiar el parser |
| No hay tarea de panel unificado | `.tasks/TASKS.md` solo registra T-071 (pestaña OpenCode dentro de `AISessionPanel`); no hay ninguna tarea para unificar o renombrar |
| Nombres "Gemini" engañosos | `ui/ai_session_panel.py` (pestaña `"Gemini chat"`, `gemini_client`), `ui/gemini_panel.py` (clase `GeminiPanel`, `"Ask Gemini AI..."`, `"🤖 Gemini AI Assistant"`, rol `"gemini"`), `ui/menu_bar.py` (`toggle_gemini`), `core/editor_view.py` (`gemini_panel`, `toggle_gemini`), `ui/sidebar.py` (provider por defecto `"Gemini"`), `ui/about_window.py` (`"Gemini 1.5"`). En realidad `ui/gemini_client.py` es un wrapper legacy sobre `AIClient`/LiteLLM con `AI_MODEL`, que puede ser cualquier proveedor |
| Historial no persistido | `ui/gemini_panel.py:113` `chat_history = []` en memoria; `ai/agent.py:166` `self.history` en memoria; `ai/opencode_cli_backend.py:36` `_session_id` solo en memoria; `core/session_manager.py` guarda UI/archivos en `.nano/session.json` pero no chats |

## Decisiones

1. **T-103 — Sincronización del bundle**: copiar al `.opencode/` del proyecto las 9 skills esenciales de la metodología express, añadir los comandos `verify.md`, `deliver.md`, `flujo.md`, `manual.md` y el agente `delivery-guard.md`; regenerar `.nano/opencode/`; actualizar `Docs/Guia_IA_Agent.md`, `README.md`, `.context/PATTERNS.md` y los tests de `test_sdd_catalog.py`. No tocar `opencode.json`. La copia de workspace sigue ganando sobre los defaults.
2. **T-104 — Panel unificado y nombres**: sustituir **solo las dos pestañas de `AISessionPanel`** por una sola vista de chat (`AIChatPanel`, etiquetada **IA Chat**) con selector de backend/modelo basado en `backend_for(role)`. La sesión interactiva de OpenCode (PTY) permanece dentro del mismo panel, pero deja de ser una conversación independiente; se mantiene separada de la terminal de comandos del editor (ADR-006). Renombrar a `ai_client`, mensajes neutrales y `toggle_ai_panel`, conservando alias temporales para compatibilidad. Los textos "Gemini" solo permanecen donde se refieran realmente a Google (catálogo y API key). **El Nano-Agent (`AgentPanel`) queda fuera del alcance**: sigue siendo la superficie de ejecución con tools y aprobación. Se añaden etiquetas claras en ambos paneles («IA Chat: conversar/explicar/obtener código» vs «Nano-Agent: delegar tareas que modifican archivos o ejecutan comandos») y un puente de dos botones: *«Delegar al agente»* (pasa el último prompt y la selección) y *«Ver en chat»*. No se comparte estado entre ambos.
3. **T-105 — Historial y continuación**: persistir cada conversación en `.nano/chat/<id>.json` con `id`, fechas, backend, modelo, workspace, archivo activo, `messages[]` y `opencode_session_id`. Añadir selector *Nueva / Continuar / Renombrar / Eliminar*. Guardar con debounce tras cada turno y cargar al arrancar. La reanudación depende del backend:
   - LiteLLM: reconstruir `messages` y pasarlos al cliente (extender la interfaz o inyectar los últimos N turnos).
   - OpenCode CLI: reutilizar `--session <id>`; si el ID expiró, crear sesión y enviar un resumen como primer mensaje.
   - ACP: reanudar `sessionId` con `session/prompt`; si falla, nueva sesión con resumen.
   - Compactación: guardar `summary` + últimos mensajes para no agotar el contexto.

## No objetivo

- No cambiar la cadena de fallback ni el contrato `Backend` (ADR-006).
- No modificar `~/.config/opencode/opencode.json`.
- No borrar aliases de compatibilidad que rompan imports existentes.
- No meter credenciales ni IDs de sesión en Git (`.nano/` está ignorado).

## Arquitectura

```
                 ┌─ LiteLLM (AIClient + messages reconstruidos)
AIChatPanel ─────┼─ OpenCode CLI (--session id guardado / resumen)
                 └─ ACP (sessionId / resumen)
        │
        ├─ selector de conversaciones → .nano/chat/<id>.json
        └─ backend_for(role) → modelo/proveedor activo
```

## Verificación

- `tests/test_sdd_catalog.py`: descubre los nuevos ítems y respeta overrides de workspace.
- `tests/test_ai_session_panel.py`: una sola vista, selector de backend y renombrado sin romper `toggle_ai_panel`.
- Tests nuevos de round-trip de historial (guardar → cargar → continuar) para los tres backends, con servidor CLI falso.
- Smoke de UI bajo `DISPLAY=:0.0`.
