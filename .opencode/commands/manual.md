---
description: Genera un manual de usuario del proyecto en español (Docs/MANUAL_USUARIO.md) a partir de su contexto y código.
---

Genera el **manual de usuario** del proyecto actual, en español, usando solo información verificable del repositorio. Argumentos: $ARGUMENTS (`--output <ruta>`, `--quick`).

## Pasos

1. Ruta de salida: `--output <ruta>` si se proporciona; si no, `Docs/MANUAL_USUARIO.md`. Con `--quick`, incluir solo Inicio rápido, Flujo y Comandos.
2. Leer `README.md`, `.context/CONTEXT.md`, `.context/STATE.md`, `.context/ROADMAP.md`, `.context/PATTERNS.md`, `.tasks/TASKS.md` y la estructura real de `core/`, `ui/`, `ai/`, `tests/` (o la que exista).
3. Escribir el manual con estas secciones:
   - **Qué es y qué hace** (1 párrafo).
   - **Inicio rápido**: requisitos, instalación, ejecución y verificación, copiando los comandos reales de `README.md` o `scripts/`.
   - **Interfaz y uso diario**: paneles, atajos y flujos que realmente existan en el código.
   - **Flujo de trabajo**: los 8 pasos de `/flujo` y la regla de verificación express.
   - **Comandos disponibles**: tabla con los comandos de OpenCode instalados y su propósito.
   - **Riesgo y aprobaciones**: tabla BAJO / MEDIO / ALTO y la regla de interrupción.
   - **Verificación antes de entregar**: `/verify`, `delivery-guard`, `/deliver` y el dossier de 7 líneas.
   - **Resolución de problemas**: errores conocidos documentados y cómo reportarlos.
4. **No inventar funcionalidades**: si algo no está verificado en el código o la documentación, escribir `no verificado`. Nunca copiar textos obsoletos de versiones anteriores sin contrastarlos.
5. Guardar el archivo y mostrar un resumen de 5 líneas: ruta, secciones, comandos detectados, fuentes consultadas y fecha.

## Salida

`✅ Manual generado: <ruta> · <n> secciones · <n> comandos · fuentes: <lista>`

📍 Flujo: <fase> · Siguiente: <T-XXX> — <tarea> · Bloqueos: <n|ninguno>
