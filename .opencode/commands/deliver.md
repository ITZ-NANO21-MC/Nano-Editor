---
description: Genera el dossier de entrega de 7 líneas por tarea y lo registra en .tasks/DELIVERY_EVIDENCE.md.
---

Genera el **dossier de entrega** de la tarea actual. Úsalo siempre antes de marcar una tarea como completada y antes de `/commit` o `/pr-summary`.

## Pasos

1. Obtener el resultado de `/verify`. Si no se ejecutó en la conversación actual, ejecutarlo.
2. Obtener la clasificación de riesgo de `security-check` (BAJO / MEDIO / ALTO).
3. Si el riesgo es **ALTO**, **no** emitir `LISTO`: pedir aprobación explícita al humano antes de continuar.
4. Invocar al subagente `delivery-guard` para revisar `git diff` y `git diff --cached`; incorporar sus hallazgos. Si no está disponible, aplicar la skill `code-reviewer`.
5. Emitir exactamente este bloque y **añadirlo** (append) a `.tasks/DELIVERY_EVIDENCE.md` con fecha/hora:

```
ID: <tarea> · riesgo: <BAJO|MEDIO|ALTO> · veredicto: <LISTO|CORREGIR>
Archivos: <lista de archivos tocados>
Qué: <una línea>
Verificación: <comandos reales y recuento exacto de /verify>
Riesgos: <ninguno | 1-3 hallazgos concretos del delivery-guard>
Siguiente: <T-XXX> — <tarea> (o "ninguna — fase completada")
Rollback: git revert <sha>
```

6. No improvisar cifras: si no se pudo ejecutar una suite, escribir literalmente `no ejecutada: <motivo>`.

## Ahorro de tokens en la revisión

- Para cambios de **documentación, etiquetas o renombrados**, omitir `delivery-guard` y usar solo `security-check` + `git diff --check`; el dossier indica `revisión: omitida (riesgo BAJO)`.
- Para cambios con lógica, pasar al `delivery-guard` **los archivos tocados y los escenarios a verificar** en el prompt, y pedir solo hallazgos accionables con severidad y veredicto. No pedir "revisa todo el repo".
- Corregir **todos** los hallazgos de una ronda en un solo bloque y re-auditar **una sola vez**. Si quedan hallazgos BAJO no bloqueantes, documentarlos en el dossier y cerrar.
- No pegar el diff completo en el dossier: solo la lista de archivos.

## Salida

El bloque anterior, sin comentarios adicionales. Este dossier es la **única** lectura que el humano necesita para tareas de riesgo BAJO o MEDIO.
