# DECISIONS - NanoEditor

> Registro de Decisiones de Arquitectura (ADR). Añadir una entrada por cada decisión relevante.
> Última actualización: 2026-10-15

## Formato ADR

```
## ADR-XXX: [Título corto de la decisión]

- **Fecha:** YYYY-MM-DD
- **Estado:** Propuesta | Aceptada | Rechazada | Reemplazada por ADR-YYY
- **Contexto:** ¿Cuál es el problema o situación que motiva la decisión?
- **Decisión:** ¿Qué se decidió hacer?
- **Justificación:** ¿Por qué esta opción y no otra?
- **Consecuencias:** Implicaciones positivas y negativas.
- **Alternativas consideradas:** Otras opciones evaluadas.
```

## Ejemplo

## ADR-000: Adopción de la metodología SDD

- **Fecha:** 2026-10-15
- **Estado:** Aceptada
- **Contexto:** El proyecto NanoEditor contaba con documentación dispersa en `Docs/` (antes `Informacion/`) y sin archivos de contexto unificados para trabajo asistido por IA.
- **Decisión:** Adoptar la metodología SDD mediante `/adopt`, generando `.context/` y `.prompts/`.
- **Justificación:** Centraliza el contexto del proyecto, facilita la planificación por fases y estandariza el flujo con agentes de IA.
- **Consecuencias:**
  - (+) Contexto unificado y trazabilidad de decisiones.
  - (−) Requiere disciplina de mantenimiento de `STATE.md` y `DECISIONS.md`.
- **Alternativas consideradas:** Mantener la documentación dispersa existente.

---

## ADR-001: Arquitectura modular por clusters

- **Fecha:** 2026-02 (registro retroactivo 2026-10-15)
- **Estado:** Aceptada
- **Contexto:** Base de código plana con dependencias circulares que dificultaba el mantenimiento.
- **Decisión:** Reestructurar en clusters funcionales (`core`, `ai`, `ui`, `terminal`, `navigation`) con imports absolutos.
- **Justificación:** Escalabilidad, testeabilidad y eliminación de dependencias circulares.
- **Consecuencias:**
  - (+) Mejor organización y navegabilidad.
  - (−) Esfuerzo de migración (ya completado en v4.0).
- **Alternativas consideradas:** Mantener estructura plana.

---

## ADR-002: Consolidación documental (rename `Informacion/` → `Docs/`)

- **Fecha:** 2026-10-15
- **Estado:** Aceptada
- **Contexto:** La carpeta `Informacion/` contenía 45 `.md` de tres generaciones (v2.x, v3.0/v3.9, v4.0) con mucha duplicación; varias funcionalidades futuras solo existían ahí y no en `.context/`.
- **Decisión:**
  1. Renombrar `Informacion/` → `Docs/`.
  2. Migrar el backlog de funcionalidades pendientes a `.context/ROADMAP.md` (fuente de verdad).
  3. Conservar como referencia histórica; purgar tras migrar (decisión posterior).
- **Justificación:** Unificar la fuente de verdad del backlog en `.context/`, evitar divergencia y ordenar la documentación.
- **Consecuencias:**
  - (+) Backlog centralizado y trazable; documentación organizada.
  - (−) Requiere actualizar referencias y revisar estado real (los docs tienen contradicciones, p. ej. plugins "✅" vs "no implementado").
- **Alternativas consideradas:** Mantener `Informacion/` como fuente de backlog (rechazada: duplicaría el roadmap).
