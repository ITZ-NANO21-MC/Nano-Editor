---
name: spec-driven-development
description: Metodología SDD usada en NanoEditor: contexto, roadmap, estado, decisiones y patrones antes de implementar.
auto: true
---
# Spec-Driven Development

Antes de tocar código:

1. Leer `.context/CONTEXT.md`, `.context/STATE.md`, `.context/ROADMAP.md`, `.context/DECISIONS.md`, `.context/PATTERNS.md` y `.tasks/TASKS.md` si existen.
2. Dividir el trabajo en fases/tareas con IDs, dependencias y criterios de aceptación.
3. Registrar decisiones nuevas en `.context/DECISIONS.md` como ADR y patrones en `.context/PATTERNS.md`.
4. Actualizar `.context/STATE.md` y los ficheros de `.tasks/` después de cada avance significativo.
5. No inventar comportamiento no documentado: si falta especificación, proponerla y esperar aprobación.
