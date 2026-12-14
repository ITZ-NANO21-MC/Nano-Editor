---
name: project-initializer
description: Crea la estructura completa de archivos de contexto (CONTEXT.md, ROADMAP.md, STATE.md, DECISIONS.md, PATTERNS.md, WORKFLOW.md), la carpeta .tasks/ y los archivos de configuración de linters para un nuevo proyecto basado en la metodología SDD con IA.
---

## 🎯 Cuándo usar esta skill  
- Cuando el usuario quiere iniciar un proyecto desde cero.  
- Cuando se ejecuta el comando `/init-project`.  

## 🧠 Información sobre los agentes de IA  
OpenCode es el orquestador principal. Los agentes especializados cumplen roles específicos y se reflejan en `**WORKFLOW**.md`.  

| Agente | Rol | Responsabilidad |  
| :--- | :--- | :--- |  
| **OpenCode** | Orquestador / Escribano / Auditor / Integrador | Planificar, ejecutar comandos, escribir archivos, auditar, gestionar repositorio, generar planes de pruebas/auditoría, integrar módulos. |  
| **DeepSeek** | Generador de Código | Generar código limpio para modelos, rutas, servicios, componentes. |  
| **Qwen** | Generador de Pruebas | Generar código de pruebas unitarias y de integración. |  
| **Gemini** | Refactorizador / Optimizador | Aplicar SOLID, separar capas, mejorar legibilidad. |  
| **Antigravity** | Auditor de Seguridad | Generar parches para vulnerabilidades críticas y altas. |  

## 🏗️ Metodología  

### 1. Recopilar información  
Pregunta al usuario:  
- **Nombre del proyecto**.  
- **Descripción corta**.  
- **Público objetivo**.  
- **Stack tecnológico** (si no lo especifica, sugiere uno moderno).  
- **Funcionalidades principales**.  

### 2. Detectar el stack y las herramientas de linting  
Basado en el stack, determinar:  
- **Lenguajes**: Python, JavaScript, TypeScript, **SQL**, Markdown, **YAML**, etc.  
- **Linters recomendados**:  
    - Python → `ruff`, `bandit`.  
    - JavaScript/TypeScript → `eslint`, `prettier`.  
    - **SQL** → `sqlfluff`.  
    - Markdown → `markdownlint`.  
    - **YAML** → `yamllint`.  

### 3. Generar archivos de contexto y tareas  

#### 📄 CONTEXT.md  
- Visión global, stack, estructura de carpetas, reglas de negocio.  

#### 📄 ROADMAP.md  
- Lista de fases (3 a 5), módulos por fase, dependencias.  

#### 📄 STATE.md  
- Estado inicial: Fase 1, primer módulo, sin bloqueos.  
- Referencia a `.tasks/**TASKS**.md`.  

#### 📄 DECISIONS.md  
- Formato **ADR** vacío con ejemplo.  

#### 📄 PATTERNS.md  
- Guía de implementación (capas, estilo, pruebas, ML).  
- **Incluir automáticamente la sección *🧹 Linting y Calidad de Código*** con:  
    - Tabla de herramientas por lenguaje (según el stack detectado).  
    - Reglas mínimas obligatorias.  
    - Convenciones de formato.  
    - Integración con el flujo (`/health-check`, pre-commit).  
    - Excepciones (archivos generados).  

#### 📄 WORKFLOW.md  
- Guía operativa del proyecto, incluyendo los pasos concretos, comandos a ejecutar, la tabla de Agentes de IA, el **sistema de tareas (`.tasks/`)** y la **fase de despliegue**. Ver plantilla actualizada abajo.  

#### 📁 .tasks/  
- **`**TASKS**.md`**: Tabla maestra de tareas (vacía o con las tareas iniciales).  
- **`HUMAN_TASKS.md`**: Tareas pendientes del humano.  
- **`AI_TASKS.md`**: Tareas pendientes de la IA.  

### 4. Generar archivos de configuración de linters  
Según el stack detectado, crear los siguientes archivos **si no existen**:  

| Archivo | Stack | Contenido base |  
| :--- | :--- | :--- |  
| `pyproject.toml` | Python | `[tool.ruff]` con `line-length = 88`, `select = [*E*, *F*, *I*, *N*, *W*, *C90*, *B*, *UP*]`. |  
| `.eslintrc.json` | JS/TS | Extends `eslint:recommended`, `@typescript-eslint/recommended`, `prettier`. Reglas: `no-console` (warn), `no-unused-vars` (error), `max-len` (100). |  
| `.prettierrc` | JS/TS | `semi: true`, `singleQuote: true`, `trailingComma: *all*`, `printWidth: 100`, `tabWidth: 2`. |  
| `.sqlfluff` | SQL | Dialecto `postgres`, `max_line_length = 100`, `capitalisation.keywords = upper`. |  
| `.markdownlint.json` | Markdown | `default: true`, `MD013: false`, `MD033: false`. |  
| `.yamllint` | YAML | `extends: default`, `line-length: max: 100`, `indentation: spaces: 2`. |  

### 4.1 Verificación express (nuevos proyectos)  
Crear además estos dos archivos desde el primer commit:  

- **`scripts/verify.sh`**: compuerta única que ejecuta tests, lint, SAST y `git diff --check`, imprime una línea ✅/❌ por compuerta y no instala dependencias. Debe poder invocarse desde `/verify`.  
- **`.context/VERIFICATION.md`**: define las compuertas, la tabla de riesgo **BAJO / MEDIO / ALTO** (idéntica a `security-check`) y el formato del dossier de 7 líneas de `/deliver`.  

Regla: en el proyecto nuevo, `/verify` y `/deliver` deben funcionar desde la primera tarea; el humano solo es interrumpido por riesgo ALTO.  

### 5. Validación  
Confirma que todos los archivos se han creado correctamente y muestra el contenido de `**ROADMAP**.md`, `**WORKFLOW**.md` y la sección de linting de `**PATTERNS**.md` para revisión.  

## 📤 Formato de salida  
- Muestra un resumen de la información recopilada.  
- Entrega cada archivo en un bloque de código con su nombre.  
- Indica el siguiente paso: ejecutar `/plan-phase`.  

---  

## 📄 Plantilla de WORKFLOW.md a generar (actualizada con Fase de Despliegue)  

```markdown  
# WORKFLOW - [NOMBRE DEL PROYECTO]  

## 🤖 AGENTES DE IA Y SUS ROLES  
| Agente | Rol | Cuándo usarlo |  
| :--- | :--- | :--- |  
| **DeepSeek** | Generador de Código | Después de `/plan-phase`, usa P-DEEPSEEK-1 para generar código. |  
| **Qwen** | Generador de Pruebas | Después de `/test-plan`, usa P-QWEN-1 con el plan generado. |  
| **Gemini** | Refactorización | Después de integrar código, usa P-GEMINI-1 para aplicar SOLID. |  
| **Antigravity** | Parches de Seguridad | Después de `/security`, usa P-ANTIGRAVITY-2 para generar parches. |  
| **OpenCode** | Orquestador / Escribano / Auditor / Integrador | Se usa en todas las fases: planificación, integración, auditoría, DevOps. |  

## 📋 SISTEMA DE TAREAS (.tasks/)  
- **`.tasks/**TASKS**.md`**: Tabla maestra con todas las tareas (ID, dueño, estado, dependencias).  
- **`.tasks/AI_TASKS.md`**: Tareas de IA pendientes.  
- **`.tasks/HUMAN_TASKS.md`**: Tareas humanas pendientes (prioridad 🔴 si bloquean IA).  
- **Flujo**: `/plan-phase` → genera automáticamente `/task-plan` → ejecutar `/task-run` o `/run-phase`.  

## 🚀 FASE 0: INICIALIZACIÓN  
1. `/init-project [**NOMBRE**] --stack [**STACK**]` (crea `.context/`, `.tasks/`, `**WORKFLOW**.md`).  
2. `/git-init --remote [**URL**]`  

## 📋 FASE 1: PLANIFICACIÓN  
1. `/plan-phase --phase 1` (selecciona fase y ejecuta `/task-plan` automáticamente).  
## Revisar `.tasks/TASKS.md` y `.tasks/HUMAN_TASKS.md`.  

## 💻 FASE 2: EJECUCIÓN DE TAREAS  
1. `/task-run --until-blocked` (ejecuta tareas de IA no bloqueadas).  
## El humano completa tareas en `.tasks/HUMAN_TASKS.md` y las marca como ✅ en `.tasks/TASKS.md`.  
3. `/task-run --resume` (reanuda tareas desbloqueadas).  
4. **Alternativa**: `/run-phase --phase N` (orquesta todo el flujo de la fase).  

## 🔒 FASE 3: VALIDACIÓN  
1. `/verify` por tarea (compuerta única, veredicto ✅/❌).  
2. `/deliver` por tarea (dossier de 7 líneas en `.tasks/DELIVERY_EVIDENCE.md`).  
3. `delivery-guard` revisa el diff antes de cerrar cada tarea.  
4. `/security --full` (pipeline de seguridad).  
5. `/health-check --full` (validación integral).  
6. `/commit *feat(fase-N): completada*` (valida y commitea).  

## 🚀 FASE 4: PREPARACIÓN PARA DESPLIEGUE (opcional)  
1. `/security --full` (última validación de seguridad).  
2. `/health-check --full` (última validación de calidad).  
3. `/dockerize --output .docker/` (containerizar la aplicación).  
4. `/observability --output .observability/` (generar configuraciones de monitoreo).  
5. `/docs --output docs/` (documentación final).  
6. `/commit *chore(release): prepare deployment*` (guardar cambios de despliegue).  
## Levantar el stack de monitoreo con Docker:  
    ```bash  
    docker-compose -f .observability/docker-compose.observability.yml up -d  
    ```  

## 🧠 REFERENCIA RÁPIDA DE COMANDOS  
| Comando | Propósito |  
| :--- | :--- |  
| `/init-project` | Inicializar proyecto. |  
| `/upgrade-context` | Migrar proyecto existente. |  
| `/plan-phase` | Planificar fases (invoca `/task-plan`). |  
| `/task-plan` | Descomponer en tareas IA/Humano. |  
| `/task-run` | Ejecutar tareas de IA. |  
| `/run-phase` | Orquestar fase completa. |  
| `/integrate` | Escribir e integrar módulo. |  
| `/verify` | Compuerta única: tests, lint, seguridad e higiene (✅/❌). |  
| `/deliver` | Dossier de entrega de 7 líneas por tarea. |  
| `/security` | Pipeline de seguridad. |  
| `/health-check` | Validación integral. |  
| `/commit` | Guardar progreso (con validaciones). |  
| `/pr-summary` | Resumen para Pull Request. |  
| `/dockerize` | Generar archivos Docker. |  
| `/observability` | Generar configuraciones de monitoreo. |  
| `/docs` | Generar documentación. |  
| `/test-plan` | Plan de pruebas (unit/integration/e2e). |  
| `/test-e2e` | Alias para E2E. |  
```  
