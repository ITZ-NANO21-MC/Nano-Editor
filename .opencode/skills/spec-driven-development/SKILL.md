---
auto: true
name: spec-driven-development
description: Metodología SDD para proyectos Fullstack y ML. Genera la estructura completa de archivos de contexto (CONTEXT.md, ROADMAP.md, STATE.md, DECISIONS.md, PATTERNS.md) y guía el desarrollo por fases modulares.
---

# Spec-Driven Development (SDD)

## 🎯 Cuándo usar esta skill
- Al iniciar un proyecto desde cero.
- Cuando el usuario describe una idea sin estructura definida.
- Para crear los artefactos de diseño iniciales.

## 🏗️ Pasos a seguir

### 1. Entender la idea
Pregunta al usuario:
- **Objetivo**: ¿Qué problema resuelve el sistema?
- **Usuarios**: ¿Quiénes lo usarán?
- **Stack tecnológico**: ¿Qué lenguajes, frameworks y bases de datos prefiere? (si no lo especifica, sugiere un stack moderno).
- **Alcance inicial**: ¿Cuál es la funcionalidad mínima viable (MVP)?

### 2. Generar los 5 archivos de contexto
Basado en la información recopilada, genera los siguientes archivos **listos para copiar**:

#### 📄 CONTEXT.md
- Visión global del proyecto.
- Stack tecnológico con versiones exactas.
- Estructura de carpetas (backend, frontend, datos, etc.).
- Entidades de datos principales (nombres de tablas/colecciones sin campos detallados).
- Reglas de negocio fijas (ej. código en inglés, comentarios en español, pruebas obligatorias).

#### 📄 ROADMAP.md
- Fases del proyecto (3 a 5 fases lógicas).
- Módulos concretos por fase (archivos a crear).
- Dependencias entre fases.

#### 📄 STATE.md
- Estado inicial: fase actual (Fase 1), módulo actual (primer módulo de la Fase 1).
- Última acción: "Ninguna".
- Siguiente acción: primer módulo.
- Sin bloqueos.
- **Regla de poda:** «Última Acción» conserva solo las 8 entradas más recientes; el resto se archiva en `Docs/archive/state-history.md` y se referencia desde el STATE. Este archivo se reenvía en cada petición, así que crece el coste de forma permanente si no se poda.

#### 📄 DECISIONS.md
- Formato ADR (Architecture Decision Record) vacío con un ejemplo.
- Encabezado con fecha, decisión, alternativas, motivación, estado.

#### 📄 PATTERNS.md
- Guía de implementación:
  - Backend: capas (routes, services, repositories), manejo de errores, validación, logging.
  - Frontend: organización (components, pages, context, hooks), estado, llamadas a API, estilos.
  - Pruebas: herramientas (pytest, Jest), estructura de tests.
  - ML (si aplica): preprocesamiento, carga de modelos.

### 3. Establecer la primera fase
Indica al usuario que el siguiente paso es ejecutar el comando `/repo-status` para inicializar el repositorio, y luego proceder con la Fase 1 usando el comando `/plan` (si está disponible) o manualmente con los prompts de generación de código.

## 📤 Formato de salida
- Cada archivo debe entregarse en un bloque de código separado.
- Etiqueta cada bloque con el nombre del archivo (ej. `## CONTEXT.md`).
- Al final, resume la primera tarea a realizar.

## ✅ Definition of Done (verificación express)
Toda tarea creada con esta metodología incorpora, desde su definición:

1. **Riesgo** BAJO / MEDIO / ALTO, calculado con la tabla de `security-check`.
2. **Compuerta única** `/verify` antes de marcar la tarea como completada; sin `✅` no se cierra.
3. **Dossier** `/deliver` de 7 líneas (ID, archivos, qué, verificación, riesgos, siguiente, rollback) guardado en `.tasks/DELIVERY_EVIDENCE.md`.
4. **Revisión independiente** del subagente de solo lectura `delivery-guard` (o la skill `code-reviewer` si no está disponible).
5. **Aprobación humana solo en riesgo ALTO**; BAJO y MEDIO avanzan sin interrumpir al usuario.

El humano no necesita releer diffs de riesgo BAJO o MEDIO: lee únicamente el dossier. Si una compuerta no se pudo ejecutar, se escribe literalmente `no ejecutada: <motivo>`; nunca se inventa un resultado verde.

## 🚫 Prohibido
- Generar código de aplicación en esta fase (solo archivos de contexto).
- Pasar por alto preguntar por el stack si no se proporciona.
- Cerrar una tarea sin `/verify` ✅, dossier y revisión independiente.
