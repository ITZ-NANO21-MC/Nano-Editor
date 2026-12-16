---
auto: true
name: workflow-enforcer
description: Obliga al agente a seguir el flujo de trabajo SDD sin saltarse pasos, verificando estado, dependencias y actualizando .tasks/ después de cada acción.
---

# Workflow Enforcer

## 🎯 Propósito
Esta skill garantiza que el agente cumpla el flujo de desarrollo definido en la metodología SDD, sin improvisar ni asumir estados incorrectos. Se carga automáticamente antes de cualquier acción que modifique el proyecto.

## 🏗️ Reglas obligatorias

### 1. Antes de cualquier acción
- **Leer** `.context/STATE.md` y `.tasks/TASKS.md`.
- **Verificar** que la acción que vas a realizar corresponde a la "Siguiente acción" del `STATE.md`.
- **Si no coincide**: DETENERSE y preguntar al humano:
  > "El STATE dice X, pero me pides Y. ¿Actualizo el STATE o cambio la acción?"

### 2. Antes de generar o modificar código
- **Leer** `.context/PATTERNS.md` para conocer las reglas de estilo y capas.
- **Verificar** que el módulo actual está en `.context/ROADMAP.md` y no ha sido completado.
- **Verificar** que no hay tareas humanas pendientes que bloqueen la tarea actual (consultar `.tasks/HUMAN_TASKS.md`).

### 3. Después de completar una tarea
- **Actualizar** `.tasks/TASKS.md`:
  - Cambiar el estado de la tarea a `✅ Completado`.
  - Registrar la fecha y el modelo utilizado en la columna "Notas".
- **Actualizar** `.context/STATE.md`:
  - "Última acción completada" = tarea actual.
  - "Siguiente acción" = siguiente tarea pendiente (o "Fase completada").
- **Ejecutar** `/verify` si la tarea modificó código; solo marcar `✅ Completado` si devuelve `✅`.
- **Ejecutar** `/deliver` y guardar el dossier de 7 líneas en `.tasks/DELIVERY_EVIDENCE.md`.
- **Verificar** si alguna tarea bloqueada se ha desbloqueado y actualizar su estado en `.tasks/TASKS.md`.

### 3.1 Definition of Done (verificación express)
Una tarea **solo** se marca como `✅ Completado` cuando se cumplen las cuatro condiciones:
1. `/verify` devolvió `✅` (o se documentó explícitamente qué compuerta no se pudo ejecutar y por qué).
2. `/deliver` emitió el dossier con riesgo BAJO / MEDIO / ALTO y veredicto `LISTO`.
3. Si el riesgo es **ALTO**, el humano aprobó esa acción concreta.
4. El subagente `delivery-guard` (o la skill `code-reviewer` si no está disponible) revisó el diff y no dejó hallazgos sin corregir.

Si falta alguna condición, la tarea queda `🔄 En progreso` o `❌ Fallido`; **nunca** se da por terminada.

### 4. Al detectar una tarea humana pendiente que bloquea trabajo de IA
- **Añadir** la tarea a `.tasks/HUMAN_TASKS.md` con prioridad 🔴 si bloquea trabajo de IA.
- **Notificar** al humano en la terminal:
  > "🔔 Tarea humana pendiente: T-XXX (bloquea T-YYY)."
- **Saltar** a la siguiente tarea no bloqueada (si `--until-blocked` está activo, detenerse).

### 5. Al finalizar una fase
- **Ejecutar** `/verify` y `/deliver` para cada tarea de la fase (dossiers acumulados en `.tasks/DELIVERY_EVIDENCE.md`).
- **Ejecutar** `/security --full`.
- **Ejecutar** `/health-check --full`.
- **Ejecutar** `/commit` con mensaje semántico (solo si las validaciones pasan).
- **Actualizar** `STATE.md` con la fase completada y la siguiente acción.
- **Solo entonces** sugerir `/plan-phase --phase N+1` o `/run-phase --phase N+1`.

### 6. Al reanudar trabajo después de intervención humana
- **Re-leer** `.tasks/TASKS.md` para verificar qué tareas se han desbloqueado.
- **Re-validar** el contexto (leer `STATE.md` actualizado, verificar si el código cambió).
- **Nunca asumir** que una tarea humana está hecha si no está marcada como `✅ Completado` en `.tasks/TASKS.md`.

## 🔔 Recordatorio obligatorio de flujo

Las personas olvidan los pasos: al finalizar cualquier tarea o petición, **toda respuesta** termina con una línea exacta:

> 📍 Flujo: <fase> · Siguiente: <T-XXX> — <tarea> · Bloqueos: <n|ninguno>

Para obtenerlo, leer `.context/STATE.md` (fase y última acción) y `.tasks/TASKS.md` (siguiente tarea ejecutable y bloqueos). Si no hay tareas pendientes, escribir `Siguiente: ninguna — fase completada`. Si el usuario pide el flujo completo, ejecutar `/flujo`.

Esta línea no sustituye la lectura de contexto: es un recordatorio, no una suposición. Si `.context/STATE.md` no existe, escribir `Flujo: sin contexto SDD` en lugar de inventar una fase.

## 🚫 Prohibiciones

- **Saltarse pasos** del flujo definido en `WORKFLOW.md`.
- **Asumir** que una tarea humana está hecha sin verificarlo en `.tasks/TASKS.md`.
- **Hacer commit** sin haber pasado `/health-check` y `/security`.
- **Modificar código** sin haber leído `PATTERNS.md`.
- **Ejecutar tareas bloqueadas**.
- **Usar `git commit --no-verify`** bajo ninguna circunstancia.
- **Continuar** si `health-check` o `security` fallan (detenerse y notificar).
- **Marcar una tarea como completada** sin `/verify` ✅ y su dossier de `/deliver`.
- **Pedir confirmación al humano** para acciones de riesgo BAJO o MEDIO (solo ALTO interrumpe; ver `security-check`).
- **Saltarse la revisión independiente** de `delivery-guard` antes de cerrar una tarea.

## 📋 Formato de actualización de `.tasks/TASKS.md`

> **Esquema canónico:** el definido en `task-coordinator` (8 columnas: ID, Tarea, Dueño, Estado, **Riesgo**, Depende de, Bloquea a, Notas). La tabla inferior es referencia histórica; si difiere, manda `task-coordinator`. Estados vigentes en el repo: `✅ Hecho`, `⬜ Pendiente`, `⛔ Descartada`, `⏳ Pendiente`.

Al actualizar, usar siempre este formato de tabla:

| ID | Tarea | Dueño | Estado | Depende de | Bloquea a | Notas |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| T-001 | Crear modelo User | IA | ✅ Completado | - | T-002 | Modelo deepseek-v4.1-flash |
| T-002 | Crear endpoint /register | IA | ⏳ Pendiente | T-001 | - | - |
| T-003 | Configurar credenciales AWS | Humano | ⏳ Pendiente | - | T-004 | - |
| T-004 | Endpoint /upload | IA | 🔒 Bloqueado | T-003 | - | Esperando credenciales |

## 🔄 Integración con comandos

Esta skill se invoca automáticamente desde:
- `/run-phase` (orquestador maestro).
- `/task-run` (ejecución de tareas).
- `/integrate` (escritura e integración de código).
- `/commit` (antes de crear el commit).
- `/security` y `/health-check` (validaciones).

## 📤 Salida esperada

Cuando la skill se aplica correctamente:
- El agente verifica el estado antes de actuar.
- Las tareas se actualizan en `.tasks/TASKS.md` después de cada acción.
- `STATE.md` refleja la realidad del proyecto.
- Los bloqueos se notifican y no se ejecutan tareas dependientes.
- Las validaciones (`/health-check`, `/security`) se ejecutan antes de cualquier commit.

## ⚠️ Nota final

Esta skill **no reemplaza** a `security-check` ni a `task-coordinator`. Trabajan juntas:
- `security-check` → clasifica el riesgo; pide confirmación **solo** en riesgo ALTO.
- `task-coordinator` → gestiona dependencias, desbloqueos y nivel de riesgo de cada tarea.
- `delivery-guard` → revisión independiente de solo lectura del diff.
- `/verify` → compuerta única con veredicto ✅/❌.
- `/deliver` → dossier de 7 líneas por tarea.
- `/ahorro` → reglas de ahorro de tokens antes de iniciar una ola.
- `workflow-enforcer` → garantiza que se sigan todos los pasos y el Definition of Done.

## 💰 Regla 7 — Ahorro de tokens (planes gratuitos)

El contexto fijo se reenvía en **cada petición**: la compactación no puede reducirlo. Por tanto:

- **Salida corta por defecto:** dossier de 7 líneas, `/verify` máximo 10 líneas, `/flujo` una línea final. Nunca pegar diffs completos salvo riesgo ALTO.
- **`/btw` para dudas:** la respuesta usa el contexto pero no se añade al historial.
- **Una tarea a la vez:** terminar (tests + commit) antes de iniciar la siguiente de la cadena.
- **Suite completa solo al cierre de ola:** por tarea, tests dirigidos. Ante un fallo flaky conocido, rerunlear solo ese test.
- **`delivery-guard` una ronda:** darle los archivos y escenarios concretos; recibir solo hallazgos accionables; corregir todos juntos y re-auditar una vez. Omitirlo en documentación/etiquetas/renombrados.
- **Commits agrupados** por cambio coherente, no por micro-tarea.
- **`STATE.md` podado:** máximo 8 entradas en «Última Acción»; el resto a `Docs/archive/state-history.md`.
- **Combina herramientas** con `execute` (Code Mode) y acota salidas de terminal (`tail`, `-q`, `--stat`, `background: true`).
- **Sesión estable por ola:** no cambiar de modelo a mitad; si hay pausa larga, `/new` con traspaso breve desde `STATE.md`.

No aplica a riesgo ALTO: interrumpir al humano y dar el detalle completo.
