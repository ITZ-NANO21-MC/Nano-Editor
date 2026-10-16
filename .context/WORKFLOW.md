# WORKFLOW - NanoEditor

Este documento describe el flujo de trabajo específico para este proyecto, incluyendo pasos, comandos y herramientas por fase.

---

## 🚀 FASE 0: INICIALIZACIÓN

1. **Adoptar/crear el proyecto**:
   ```bash
   /adopt                 # Proyecto existente (este caso)
   /init-project [NOMBRE] --stack [STACK]   # Proyecto nuevo
   ```

2. **Inicializar/sincronizar repositorio Git**:
   ```bash
   /git-init --remote https://github.com/ITZ-NANO21-MC/Nano-Editor.git
   ```

3. **Revisar y ajustar**:
   - `.context/CONTEXT.md`: verificar stack, estructura y reglas.
   - `.context/ROADMAP.md`: ajustar fases y módulos.

---

## 📋 FASE 1: PLANIFICACIÓN

1. **Ver fases disponibles**:
   ```bash
   /plan-phase --list
   ```

2. **Seleccionar fase**:
   ```bash
   /plan-phase --phase 1
   ```

---

## 💻 FASE 2: GENERACIÓN DE CÓDIGO E INTEGRACIÓN (Por módulo)

### 2.1 Generar el código
- **Herramienta**: DeepSeek Chat · **Prompt**: P-DEEPSEEK-1
- **Contexto**: incluir `.context/CONTEXT.md` y `.context/PATTERNS.md`.

### 2.2 Escribir el archivo
- **Herramienta**: OpenCode

### 2.3 Integrar el módulo (IMPORTANTE)
```bash
/integrate --code "$(cat {ruta})" --name {nombre} --path {ruta}
```

### 2.4 Refactorización (opcional)
- **Herramienta**: Gemini Chat · **Prompt**: P-GEMINI-1

### 2.5 Generar pruebas
```bash
/test-plan {ruta} --deep
```
- Luego Qwen genera el código (P-QWEN-1) y OpenCode lo escribe en `tests/`.

### 2.6 Auditar seguridad
```bash
/audit-plan {ruta} --owasp --deps
```
- Luego Antigravity genera parches (P-ANTIGRAVITY-2) y OpenCode los aplica.

### 2.7 Guardar progreso
```bash
/commit "feat({módulo}): descripción de los cambios"
```

---

## 📄 FASE 3: DOCUMENTACIÓN Y OBSERVABILIDAD

```bash
/docs --output docs/
/observability --output .observability/
```

---

## 🐳 FASE 4: DESPLIEGUE

```bash
/dockerize --output .docker/
docker-compose -f .docker/docker-compose.yml up --build
```

---

## 🔁 FASE 5: COLABORACIÓN Y MANTENIMIENTO

```bash
/pr-summary --base main --output docs/PR_SUMMARY.md
```
- P-MAINTENANCE-1: actualizar `STATE.md`.
- P-MAINTENANCE-2: registrar decisiones en `DECISIONS.md`.
- P-MAINTENANCE-3: planificar la siguiente iteración.

---

## 🤖 AGENTES DE IA Y SUS ROLES

| Agente | Rol | Cuándo usarlo |
| :--- | :--- | :--- |
| **DeepSeek Chat** | Generador de Código | Tras `/plan-phase`, usar P-DEEPSEEK-1 para cada archivo del módulo. |
| **Qwen Chat** | Generador de Pruebas | Tras `/test-plan`, usar P-QWEN-1 con el plan generado. |
| **Gemini Chat** | Refactorización | Tras integrar el código, usar P-GEMINI-1 para aplicar SOLID. |
| **Antigravity CLI** | Parches de Seguridad | Tras `/audit-plan`, usar P-ANTIGRAVITY-2 para generar parches. |
| **OpenCode** | Orquestador / Escribano / Auditor | Se usa en todas las fases: planificación, integración, auditoría y control de versiones. |

---

## 📝 NOTAS ESPECÍFICAS DEL PROYECTO

- Aplicación de **escritorio (GUI)**: para probar cambios de UI puede requerirse entorno con display.
- **Entorno virtual:** `scripts/run.sh` activa `/home/nano/Documentos/env`. Para tests usar `./scripts/run_tests.sh`.
- Documentación histórica en `Informacion/` (no duplicar; referenciar).
- `legacy/` y archivos `.bak` NO forman parte del código activo.
- Antes de un commit, ejecutar la suite de tests (`./scripts/run_tests.sh`).

---

## 🧠 REFERENCIA RÁPIDA DE COMANDOS

| Comando | Propósito |
| :--- | :--- |
| `/init-project` | Inicializar proyecto y contexto. |
| `/git-init` | Inicializar repositorio Git. |
| `/plan-phase` | Planificar fases. |
| `/integrate` | Integrar módulo. |
| `/test-plan` | Generar plan de pruebas. |
| `/audit-plan` | Generar plan de auditoría. |
| `/audit` | Ejecutar auditoría. |
| `/docs` | Generar documentación. |
| `/observability` | Configurar observabilidad. |
| `/dockerize` | Generar archivos de Docker. |
| `/pr-summary` | Resumen para Pull Request. |
| `/repo-status` | Ver estado del repositorio. |
| `/commit` | Crear commit semántico. |
| `/branch` | Crear y cambiar de rama. |
| `/tag` | Crear etiqueta de versión. |
| `/sync` | Sincronizar con remoto. |
| `/analyze` | Analizar proyecto existente. |
| `/adopt` | Adoptar proyecto legado. |
