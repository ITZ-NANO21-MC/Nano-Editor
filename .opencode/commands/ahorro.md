---
description: Recuerda las reglas de ahorro de tokens de la metodología SDD y cómo aplicarlas en la sesión actual.
---

Muestra las reglas de ahorro de tokens **sin modificar archivos**. Úsalo al iniciar una ola o cuando el saldo del plan gratuito esté bajando.

## Reglas (en orden de impacto)

1. **Dossier de 7 líneas** — es la única lectura del humano para riesgo BAJO/MEDIO. No pidas diffs ni reportes largos. Dudas rápidas: `/btw <pregunta>` (responde sin añadirse al historial).
2. **Una tarea a la vez** — cadena secuencial desbloqueante: no iniciar la N+1 hasta que la N pase tests y esté commiteada.
3. **Tests dirigidos por tarea; suite completa solo al cierre de ola** — si falla un test flaky conocido, rerunlea **ese test**, no toda la suite.
4. **`delivery-guard` con prompt quirúrgico** — indicar archivos cambiados y escenarios a verificar; pedir solo hallazgos accionables + severidad + veredicto. Corregir todos los hallazgos en **una ronda** y re-auditar **una vez**. Saltar la auditoría en cambios de documentación, etiquetas o renombrados.
5. **Commits agrupados por cambio coherente** — varias tareas pequeñas pueden compartir commit; no un commit por micro-cambio.
6. **`.context/STATE.md` podado** — conservar solo las 8 entradas más recientes en «Última Acción»; archivar el resto en `Docs/archive/state-history.md`. Los archivos de instrucciones se reenvían en cada petición y la compactación no puede evitarlo.
7. **Contexto fijo breve** — descripciones de skills/references cortas y específicas; adjuntar references solo cuando hagan falta; evitar cargar varios skills de análisis a la vez.
8. **Code Mode** — combinar `grep`/`read` independientes en `execute` y devolver solo lo relevante, sin traer valores intermedios.
9. **Terminal con salida acotada** — `tail`, `-q`, `--stat`; comandos largos con `background: true`; redirigir salidas grandes a archivo y leer rodajas.
10. **Sesión estable por ola** — no cambiar de modelo a mitad; la caché de prompt (TTL ~5 min) es lo que más abarata cada mensaje. Si hubo pausa larga, abrir `/new` con un traspaso corto desde `STATE.md`.

## Configuración recomendada (`~/.config/opencode/opencode.json`)

```jsonc
{
  "$schema": "https://opencode.ai/config.json",
  "compaction": {
    "background": false,
    "keep": { "tokens": 15000 }
  }
}
```

`background: false` evita pagar resúmenes que nunca se usan. No tocar `model` ni credenciales sin autorización.

## Salida

Las 10 reglas en una línea cada una, más:

📍 Flujo: <fase> · Siguiente: <T-XXX> — <tarea> · Bloqueos: <n|ninguno>
