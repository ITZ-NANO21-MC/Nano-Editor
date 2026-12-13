# Plan de prioridad y flujo secuencial desbloqueante

**Fecha original:** 2026-12-12 · **Reordenado:** 2026-12-13
**Estado:** aprobado por el usuario
**Objeto:** ordenar las 26 tareas pendientes por prioridad e impacto, evitando retrabajo en los bindings de Enter/Tab y en la documentación.

## Criterio de prioridad

1. **Bug visible y base compartida** (atajos): cuanto antes, más barato; desbloquea otras tareas.
2. **Impacto diario en la escritura** (autocompletado, edición, menú contextual).
3. **Integridad de datos y del workspace** (test explorer, recarga externa, sesión).
4. **Idea original: OpenCode administrando NanoEditor** (MCP, panel, historial).
5. **Idioma y documentación coherente** (después de renombrar y de añadir atajos).
6. **Pesado/opcional** (PTY, LSP, caché), con riesgo ALTO por dependencias nuevas.

## Olas

| Ola | Tareas | Impacto | Por qué aquí |
|---|---|---|---|
| **1. Base y edición** | T-099, T-094, T-103, T-095, T-102, T-100, T-097, T-108, T-109 | 🔴 Muy alto | Corrige `claclass`, crea la tabla única de atajos, alinea el bundle y agrupa todo lo que toca Enter/Tab/popup para no rehacerlo |
| **2. Integridad y workspace** | T-091, T-093, T-096, T-092, T-098 | 🟠 Alto | Root correcto en tests, recarga externa sin perder buffer, layout, file tree y persistencia de sesión |
| **3. OpenCode administra NanoEditor** | T-076, T-075, T-104, T-106, T-105 | 🟠 Alto (estratégico) | Requisitos opcionales, MCP cableado, panel unificado y nombres honestos, visor de eventos ACP con slash commands e historial persistente |
| **4. Idioma y cierre documental** | T-087, T-088, T-089, T-090 | 🟡 Medio | T-090 va después de T-104 y T-108 para no documentar nombres ni atajos obsoletos |
| **5. Pesado / opcional** | T-107, T-101, T-046 | 🟢 Bajo-medio | PTY con emulación, LSP opcional y caché; mayor coste y riesgo |

## Cadena principal (secuencial desbloqueante)

```
T-099 → T-094 → T-103 → T-095 → T-102 → T-100 → T-097 → T-108 → T-109
      → T-091 → T-093 → T-096 → T-092 → T-098
      → T-076 → T-075 → T-104 → T-106 → T-105
      → T-087 → T-088 → T-089 → T-090
      → T-107 → T-101 → T-046
```

**Regla de ejecución:** no iniciar la tarea N+1 hasta que la N pase sus tests y esté commiteada. Si una falla, se corrige dentro de esa tarea; no se avanza.

## Criterio de salida de cada eslabón

1. Test que falló antes del fix y pasa después (TDD).
2. `/verify` en verde y revisión de `delivery-guard`.
3. Dossier de 7 líneas con riesgo y siguiente tarea.
4. Commit con Conventional Commits.
5. `.tasks/TASKS.md` actualizado.

## Nota sobre el tiempo del usuario

Para reducir la revisión manual se aplica el protocolo express: compuertas automáticas, dossier corto y suspensión solo en riesgo **ALTO**. Las tareas de la ola 1 y 2 son las que más se notan; las de la ola 5 se pueden diferir sin bloquear las anteriores.
