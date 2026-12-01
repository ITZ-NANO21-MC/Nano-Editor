# TAREAS HUMANAS - NanoEditor (Fase 3)

> 10 tareas humanas: 8 planificadas el 2026-10-21 + 2 propuestas de Fase 4. Ninguna completada todavía.
> Tabla maestra: `.tasks/TASKS.md` · Tareas IA: `.tasks/AI_TASKS.md`.
> Las decisiones bloquean tareas concretas de la **Parte 4** y del bloque de propuestas; las Partes 1-3 (36 tareas) no dependen de ninguna.

## 🔴 Alta prioridad (bloquean trabajo de IA)

- [ ] **T-H101**: Aprobar el orden/prioridad de los módulos de la Fase 3
    - Bloquea: T-001 (arranque de fase)
    - Propuesta: Onda 1 = cierre UX del debugger (A) · Onda 2 = plugins + snippets (B, C) · Onda 3 = testing + IA (D, E)
    - Instrucciones: responder "s" a la propuesta o indicar otro orden

- [ ] **T-H102**: Aprobar la política de sandboxing de plugins
    - Bloquea: T-018
    - Decidir la superficie de API permitida a los plugins: `fs` (sólo lectura o también escritura), `subprocess`, red, y si los plugins se ejecutan en proceso o en subproceso aislado
    - Instrucciones: documentar la política en `.context/DECISIONS.md` (nuevo ADR) antes de implementar

- [ ] **T-H103**: Elegir proveedor de búsqueda web y configurar su API key
    - Bloquea: T-037
    - Opciones de referencia: Tavily, Brave Search, Serper (todas con plan gratuito limitado)
    - Instrucciones: la clave va en `.env` como `SEARCH_API_KEY` (no versionar); documentar el proveedor en `.context/DECISIONS.md`

- [ ] **T-H107**: Revisión de prompts de IA y de los datos enviados a terceros
    - Bloquea: T-026, T-041, T-047
    - Revisar los prompts nuevos (CoT, generación de snippets, code review) y qué código/contexto se envía a modelos externos
    - Instrucciones: anotar correcciones en `.context/PATTERNS.md` y aprobar antes de que la IA escriba los prompts

## 🟡 Media prioridad

- [ ] **T-H104**: Decidir si `browser_action` (Playwright) entra en el alcance
    - Bloquea: T-040
    - Impacto: instala `playwright` + descarga de navegadores (~300MB) y añade una dependencia de red
    - Instrucciones: "sí, con Playwright" / "no, usar sólo `search_web` + `read_url_content`" / "aplazar a la Fase 4"

- [ ] **T-H105**: Definir el endpoint/índice del marketplace u omitir el marketplace
    - Bloquea: T-019
    - Opciones: índice propio (URL + esquema JSON), marketplace público, o instalación local por carpeta
    - Instrucciones: si se omite, T-019 se descarta y se documenta la decisión

- [ ] **T-H106**: Revisión UX de Extensions / Snippets / Test Explorer
    - Bloquea: cierre de la fase
    - Revisión visual y de flujo de los tres paneles nuevos, con el mismo formato que `.tasks/DEBUGGER_UX_CHECKLIST.md`
    - Instrucciones: ejecutar la app bajo display (real o Xvfb) y documentar checklist + validación automatizada

## 🟢 Baja prioridad

- [ ] **T-H108**: Política de cache de respuestas
    - Bloquea: T-046
    - Decidir qué respuestas se cachean (sólo consultas de lectura y sin secretos), TTL por defecto y si la caché se persiste entre sesiones
    - Instrucciones: documentar en `.context/DECISIONS.md`

## 🔵 Propuestas de Fase 4 (backend OpenCode / skills)

- [ ] **T-H109**: Decidir si OpenCode es backend opcional o por defecto y quién gestiona credenciales
    - Bloquea: T-050, T-051
    - Contexto: `opencode` 1.19.5 instalado; ACP usa credenciales propias (`opencode auth login`) y no recarga configuración en caliente
    - Instrucciones: mantener `AI_BACKEND=litellm` por defecto salvo decisión explícita; documentar en un ADR nuevo

- [ ] **T-H110**: Decidir si la auto-inyección de skills queda desactivada por defecto
    - Bloquea: T-053
    - Recomendación: `AI_SKILLS_AUTO=false`; selección manual y máx. 1-2 skills con aviso visible
    - Instrucciones: documentar la política en `.context/DECISIONS.md`

## 📌 Notas

- La **Parte 1** (T-001…T-010, T-028, T-029 — 12 tareas) está **completada**; dependió de **T-H101**.
- **T-H101** era la única decisión imprescindible para arrancar la fase; el resto afecta a 11 tareas concretas (8 de la Parte 4 y 3 de propuestas).
- Una tarea IA bloqueada no detiene el resto del trabajo: se puede avanzar en las 40 tareas IA no bloqueadas.
- Orden de trabajo sugerido: resolver T-H102, T-H103 y T-H107 durante las Partes 2-3; T-H109/T-H110 antes de iniciar el bloque de propuestas de Fase 4.
