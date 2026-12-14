---
description: Recuerda el flujo canónico de desarrollo, la fase actual, la siguiente tarea y los bloqueos.
---

Muestra el **flujo de trabajo** y el estado actual del proyecto. **No modifiques archivos.**

## Pasos

1. Leer `.context/STATE.md`, `.tasks/TASKS.md` y, si existe, `.context/ROADMAP.md`.
2. Extraer: fase activa, última acción, siguiente bloque/tarea y tareas bloqueadas o con dependencias insatisfechas.
3. Imprimir el flujo canónico (abajo) marcando con `▶` el paso actual y con `✅` los completados.
4. Terminar **siempre** con la línea de recordatorio.

## Flujo canónico

```
1. /init-project → .context/, .tasks/, linters, scripts/verify.sh, .context/VERIFICATION.md
2. /git-init --remote <url>
3. /plan-phase --phase N → /task-plan (tareas IA/Humano con dependencias y riesgo)
4. /task-run | /run-phase --phase N → ejecutar respetando dependencias
5. Por tarea: /verify → delivery-guard → /deliver (dossier de 7 líneas)
   · BAJO/MEDIO avanzan sin interrumpir · ALTO requiere aprobación
6. Si hay dependencia humana: notificar y reanudar con --resume
7. Cierre de fase: /security --full → /health-check --full → /commit → /pr-summary
8. Despliegue: /dockerize → /observability → /docs
```

## Salida

```
FLUJO: <fase> · paso actual <n>/8
✅ 1 … ▶ 4 … ⬜ 5 …
Siguiente: <T-XXX> — <tarea>
Bloqueos: <ninguno | lista concreta>
```

📍 Flujo: <fase> · Siguiente: <T-XXX> — <tarea> · Bloqueos: <n|ninguno>
