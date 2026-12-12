# Plan de prioridad y flujo secuencial desbloqueante

**Fecha:** 2026-12-12
**Estado:** propuesto
**Objeto:** ordenar las tareas pendientes de mayor prioridad en una cadena donde cada tarea desbloquea la siguiente.

## Criterio de prioridad

1. **Corrección funcional visible** (autocompletado y testimonio del workspace).
2. **Seguridad de datos** (recarga externa sin perder buffer).
3. **UX crítica de uso diario** (atajos, layout, árbol).
4. **Persistencia** (sesión).
5. **Mejoras diferibles** (i18n, MCP, LSP, requisitos).

## Cadena principal (P0)

| Orden | Tarea | Por qué va ahí | Desbloquea |
|---:|---|---|---|
| 1 | **T-099** Reemplazo de prefijo | Bug visible (`claclass`); base para cualquier autocompletado | T-094 |
| 2 | **T-094** Auditoría de atajos | Resuelve `Ctrl+L` doble; necesario antes de tocar el popup | T-095 |
| 3 | **T-095** Autocompletado en hilo + Esc/Tab | Depende de T-099 y T-094; quita lentitud y cierra popup | T-102 |
| 4 | **T-102** Filtrado estilo VS Code | Mantiene el popup abierto y re-filtra mientras se escribe; depende del hilo y del reemplazo | T-100 |
| 5 | **T-100** Proveedor estático por lenguaje | Aporta completions a no-Python sobre el popup ya filtrable | T-091 |
| 6 | **T-091** Test Explorer por workspace | Corrección funcional: tests del directorio correcto | T-093 |
| 7 | **T-093** Recarga externa segura | Evita perder cambios; usando el workspace ya corregido | T-096 |
| 8 | **T-096** Layout expansible | UX diaria al ocultar paneles | T-092 |
| 9 | **T-092** File tree: acciones y watcher | UX de explorador; tras estabilizar layout | T-098 |
| 10 | **T-098** Sesión con fuente/apariencia/backends | Persistencia final del estado ajustado | — |

**Regla de ejecución:** no se inicia la tarea N+1 hasta que la N pase sus tests y esté commiteada. Si una falla, se corrige dentro de esa tarea; no se avanza.

## Cadenas secundarias (P1/P2)

- **i18n:** T-087 → T-088 → T-089 → T-090.
- **Formatos y extensiones:** T-076 → T-075 (MCP automático).
- **Opcional/pesado:** T-097 (auto-indent), T-101 (LSP), después de la cadena P0.

## Criterio de salida de cada eslabón

- Test que falló antes del fix y pasa después.
- UI smoke cuando la tarea toca widgets.
- Commit con mensaje Conventional Commits.
- `.tasks/TASKS.md` actualizado con el estado.

## Nota

El orden no es por facilidad, sino por **dependencia y riesgo**: T-099 y T-094 corrigen la base del autocompletado; T-091 y T-093 evitan información incorrecta o pérdida de trabajo; el resto son mejoras de interfaz ya sobre una base estable.
