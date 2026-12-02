# TAREAS HUMANAS - NanoEditor (Fase 3)

> 10 tareas humanas: 8 planificadas el 2026-10-21 + 2 propuestas de Fase 4. **10 completadas el 2026-12-01.**
> Tabla maestra: `.tasks/TASKS.md` · Tareas IA: `.tasks/AI_TASKS.md` · Detalle de decisiones: `.context/DECISIONS.md` (ADR-005).
> Resultado: 0 tareas IA bloqueadas por decisiones humanas; T-019 y T-040 quedan descartadas.

## ✅ Alta prioridad

- [x] **T-H101**: Aprobar el orden/prioridad de los módulos de la Fase 3
    - **Decisión:** orden actual aprobado. Partes 1 y 2 completadas; Parte 3 = snippets → performance/runner → agente/tools.
- [x] **T-H102**: Aprobar la política de sandboxing de plugins
    - **Decisión:** sólo lectura del workspace; prohibir escritura, `subprocess` y red; plugins ejecutados en proceso. Implementar en T-018 con tests.
- [x] **T-H103**: Elegir proveedor de búsqueda web y configurar su API key
    - **Decisión:** **Tavily**. La clave se guarda como `SEARCH_API_KEY` en `.env` (no versionar). Implementar en T-037.
- [x] **T-H107**: Revisión de prompts de IA y de los datos enviados a terceros
    - **Decisión:** contexto mínimo y sin secretos; prompts nuevos (CoT, snippets, code review) revisados antes de aprobarlos. Política registrada en `.context/PATTERNS.md`.

## ✅ Media prioridad

- [x] **T-H104**: Decidir si `browser_action` (Playwright) entra en el alcance
    - **Decisión:** **no**. Sólo `search_web` + `read_url_content`. T-040 se descarta formalmente.
- [x] **T-H105**: Definir el endpoint/índice del marketplace u omitir el marketplace
    - **Decisión:** instalación local únicamente (copiar `.py` a `.nano/plugins/`). T-019 se descarta formalmente.
- [x] **T-H106**: Revisión UX de Extensions / Snippets / Test Explorer
    - **Decisión:** checklist con el formato de `.tasks/DEBUGGER_UX_CHECKLIST.md` + validación automatizada bajo X11 virtual, al cerrar la fase.

## ✅ Baja prioridad

- [x] **T-H108**: Política de caché de respuestas
    - **Decisión:** cachear sólo consultas de lectura sin secretos, en memoria, con TTL de 1 hora. Implementar en T-046.

## ✅ Propuestas de Fase 4 (backend OpenCode / skills)

- [x] **T-H109**: Decidir si OpenCode es backend opcional o por defecto y quién gestiona credenciales
    - **Decisión:** OpenCode **opcional**; `AI_BACKEND=litellm` permanece por defecto. Las credenciales las gestiona `opencode auth login`.
- [x] **T-H110**: Decidir si la auto-inyección de skills queda desactivada por defecto
    - **Decisión:** auto-inyección **activada con aviso visible**, máximo 1-2 skills, mostrando cuáles se usaron. Implementar en T-053.

## 📌 Notas

- Las decisiones se registraron en `.context/DECISIONS.md` como ADR-005 y se reflejaron en `.tasks/TASKS.md` y `.context/STATE.md`.
- Ninguna tarea IA sigue bloqueada por una decisión humana. T-052, T-054 y T-056 dependen sólo de T-050/T-055.
- T-019 y T-040 pasan a la sección *Descartadas* de `.tasks/AI_TASKS.md`.
