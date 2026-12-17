# Dossier de entrega — 2026-12-16 (bibliotecas de snippets)

- **ID:** T-118 + T-119 (15 bibliotecas nuevas + soporte de `prefix`; riesgo BAJO).
- **Archivos:** 15 JSON nuevos en `core/snippets/library/`, `core/snippets/snippet_library.py`, `Docs/specs/2026-12-15-snippet-library-schema.md`, `tests/test_snippet_libraries_extended.py`, 2 test files ajustados, artefactos SDD.
- **Qué:** 25 lenguajes con biblioteca propia; el campo `prefix` declarado manda sobre la clave; extensiones nuevas y nombres especiales (`Dockerfile`, `.gitignore`, `.jsx`/`.tsx`); `$` literales escapados en PHP/gitignore y placeholder anidado corregido en C#.
- **Verificación:** 109 tests de snippets/completación en verde; auditoría `delivery-guard` LISTO; suite completa `564 passed, 1 failed` (único fallo: `test_large_file_lexing_budget`, presupuesto de performance preexistente).
- **Riesgos:** se mitigaron los tres fallos deterministas por recuentos fijos; el `prefix` declarado cambia el disparador de 6 snippets de los 10 JSON previos (intencionado). Esos 10 archivos se incluyen en el commit porque el usuario los editó como primera tanda de esta misma ampliación.
- **Siguiente:** ola 2 — T-091 → T-093 → T-096 → T-092 → T-098 (cadena secuencial desbloqueante).
- **Rollback:** revertir el commit de este lote; los JSON de los 10 lenguajes previos quedan intactos.
