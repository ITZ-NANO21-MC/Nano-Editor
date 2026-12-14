---
name: task-coordinator
description: Gestiona las dependencias entre tareas IA y Humano, bloquea/desbloquea tareas según su estado, y notifica al humano cuando se requiere su intervención.
---

## 🎯 Propósito  
Esta skill garantiza que las tareas se ejecuten en el orden correcto, respetando las dependencias entre tareas de IA y tareas humanas. Evita que el agente ejecute tareas bloqueadas y notifica al humano cuando su intervención es necesaria.  

## 🏗️ Reglas de coordinación  

### 1. Verificación de dependencias  
Antes de ejecutar cualquier tarea de IA (desde `/task-run` o `/run-phase`):  

- **Leer** `.tasks/**TASKS**.md` (tabla maestra).  
- **Identificar** la columna *Depende de* de la tarea actual.  
- **Para cada dependencia**:  
    - Buscar la tarea en `.tasks/**TASKS**.md`.  
    - Verificar su estado:  
    - `✅ Completado` → dependencia satisfecha.  
    - `⏳ Pendiente`, `🔄 En progreso`, `🔒 Bloqueado`, `❌ Fallido` → dependencia NO satisfecha.  

### 2. Bloqueo de tareas  
Si una tarea tiene dependencias no satisfechas:  
- **Marcar** la tarea como `🔒 Bloqueado` en `.tasks/**TASKS**.md`.  
- **Registrar** en la columna *Notas* la razón: `Bloqueada por T-**XXX** (estado)`.  
- **No ejecutar** la tarea.  
- **Continuar** con la siguiente tarea ejecutable (si `--until-blocked` NO está activo).  
- **Detener** la ejecución si `--until-blocked` está activo.  

### 3. Notificación al humano  
Si la tarea bloqueada depende de una tarea humana:  
- **Añadir** la tarea humana a `.tasks/HUMAN_TASKS.md` con prioridad 🔴 si bloquea trabajo de IA.  
- **Notificar** en la terminal:  
    ```  
    🔔 Tarea humana pendiente que bloquea trabajo de IA:  
    - T-**XXX**: [Descripción]  
    Bloquea: T-**YYY** (tarea de IA)  
    Instrucciones: [detalle o enlace]  
    ```  
- **No continuar** con la tarea bloqueada hasta que la dependencia se complete.  

### 4. Desbloqueo de tareas  
Cuando una tarea (IA o Humano) se completa:  
- **Actualizar** su estado a `✅ Completado` en `.tasks/**TASKS**.md`.  
- **Buscar** todas las tareas que dependen de ella (columna *Depende de*).  
- **Para cada tarea dependiente**:  
    - Verificar si todas sus dependencias están ahora completadas.  
    - Si es así, cambiar su estado de `🔒 Bloqueado` a `⏳ Pendiente`.  
    - Registrar en *Notas*: `Desbloqueada por T-**XXX**`.  
- **Actualizar** `.tasks/AI_TASKS.md` y `.tasks/HUMAN_TASKS.md` según corresponda.  

### 5. Gestión de tareas humanas  
- **Al crear** una tarea humana (desde `/task-plan`):  
    - Añadirla a `.tasks/**TASKS**.md` con dueño *Humano*.  
    - Añadirla a `.tasks/HUMAN_TASKS.md` con prioridad según si bloquea IA (🔴) o no (🟡/🟢).  
- **Al completar** una tarea humana (el humano la marca):  
    - Actualizar `.tasks/**TASKS**.md` (estado `✅ Completado`).  
    - Eliminarla de `.tasks/HUMAN_TASKS.md`.  
    - Verificar si desbloquea tareas de IA y notificar.  

### 6. Gestión de tareas de IA  
- **Al crear** una tarea de IA (desde `/task-plan`):  
    - Añadirla a `.tasks/**TASKS**.md` con dueño *IA*.  
    - Añadirla a `.tasks/AI_TASKS.md` si no está bloqueada.  
- **Al completar** una tarea de IA (desde `/task-run`):  
    - Actualizar `.tasks/**TASKS**.md` (estado `✅ Completado`).  
    - Eliminarla de `.tasks/AI_TASKS.md`.  
    - Verificar si desbloquea otras tareas.  

### 7. Clasificación de riesgo y aprobación selectiva
Toda tarea lleva una columna **Riesgo** calculada con la tabla de `security-check` (BAJO / MEDIO / ALTO):

- **BAJO / MEDIO**: la tarea avanza sin interrumpir al humano; `/verify` y `/deliver` son suficientes.
- **ALTO**: marcar la tarea como `🔒 Requiere aprobación` hasta que el humano apruebe esa acción concreta. Solo entonces pasar a `⏳ Pendiente`.
- **No notificar** al humano por riesgo BAJO o MEDIO: las notificaciones se reservan para dependencias humanas y riesgo ALTO. Esto evita interrumpir al usuario con cada tarea.
- Al completar una tarea, `/deliver` registra el riesgo en `.tasks/DELIVERY_EVIDENCE.md` junto al veredicto de `/verify`.

## 📋 Formato de los archivos `.tasks/`  

### `.tasks/TASKS.md` (Tabla maestra)  
```markdown  
# TAREAS DEL PROYECTO  

| ID | Tarea | Dueño | Estado | Riesgo | Depende de | Bloquea a | Notas |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| T-001 | Crear modelo User | IA | ✅ Completado | BAJO | - | T-002 | deepseek-v4.1-flash |
| T-002 | Crear endpoint /register | IA | ⏳ Pendiente | MEDIO | T-001 | - | - |
| T-003 | Configurar credenciales AWS | Humano | ⏳ Pendiente | ALTO | - | T-004 | Requiere aprobación |
| T-004 | Endpoint /upload | IA | 🔒 Bloqueado | ALTO | T-003 | - | Esperando credenciales |
```  

### `.tasks/AI_TASKS.md` (Solo tareas de IA)  
```markdown  
# TAREAS DE IA  

## Pendientes  
- [ ] **T-**002****: Crear endpoint /register (depende de: T-**001** ✅)  
- [ ] **T-**005****: Crear tests de /register (depende de: T-**002** ⏳)  

## Bloqueadas  
- [ ] **T-**004****: Endpoint /upload (bloqueada por: T-**003** - Humano)  
```  

### `.tasks/HUMAN_TASKS.md` (Solo tareas humanas)  
```markdown  
# TAREAS HUMANAS  

## 🔴 Alta prioridad (bloquean trabajo de IA)  
- [ ] **T-**003****: Configurar credenciales **AWS**  
    - Bloquea: T-**004** (Endpoint /upload)  
    - Instrucciones: [detalle]  

## 🟡 Media prioridad  
- [ ] **T-**006****: Diseñar logo  

## 🟢 Baja prioridad  
- [ ] (ninguna)  
```  

## 🔄 Integración con otras skills y comandos  

### Con `workflow-enforcer`  
- `task-coordinator` se invoca **después** de que `workflow-enforcer` haya verificado el estado general.  
- `workflow-enforcer` asegura que se lean `.tasks/` y `**STATE**.md`; `task-coordinator` se encarga de la lógica de dependencias.  

### Con `/task-run`  
- `/task-run` invoca a `task-coordinator` para:  
    - Filtrar tareas ejecutables.  
    - Marcar tareas bloqueadas.  
    - Notificar al humano.  
    - Desbloquear tareas al completar.  

### Con `/run-phase`  
- `/run-phase` invoca a `task-coordinator` en cada paso de ejecución.  
- `task-coordinator` gestiona los bloqueos y las notificaciones durante toda la fase.  

## ⚠️ Reglas críticas  

1. **Nunca ejecutar una tarea bloqueada**: si una dependencia no está completada, la tarea se marca como `🔒 Bloqueado`.  
2. **Nunca asumir que una tarea humana está hecha**: verificar siempre en `.tasks/**TASKS**.md`.  
3. **Notificar siempre al humano cuando se bloquea una tarea**: añadirla a `.tasks/HUMAN_TASKS.md` con prioridad.  
4. **Desbloquear tareas automáticamente** cuando sus dependencias se completan.  
5. **Mantener los tres archivos (`.tasks/**TASKS**.md`, `AI_TASKS.md`, `HUMAN_TASKS.md`) sincronizados**: son vistas diferentes de la misma información.  
6. **Registrar en *Notas*** la razón del bloqueo o desbloqueo.  
7. **No interrumpir al humano** por tareas de riesgo BAJO o MEDIO: solo por dependencias humanas o riesgo ALTO.  
8. **No marcar una tarea completada** sin `/verify` ✅ y su dossier de `/deliver`.  

## 📤 Salida esperada  

Cuando `task-coordinator` se aplica correctamente:  
- Las tareas bloqueadas se identifican y no se ejecutan.  
- El humano recibe notificaciones claras de las tareas que debe completar.  
- Las tareas se desbloquean automáticamente cuando sus dependencias se completan.  
- Los tres archivos de `.tasks/` reflejan el estado real del proyecto.  

## 🔄 Flujo de trabajo típico  

```  
1. /task-plan → genera .tasks/ con todas las tareas  
2. /task-run → invoca a task-coordinator  
3. task-coordinator filtra tareas:  
    - Ejecutables (dependencias completadas) → pasan a ejecución  
    - Bloqueadas (dependencias pendientes) → se marcan 🔒 y se notifica  
## Al completar una tarea, task-coordinator:  
    - Actualiza su estado  
    - Verifica si desbloquea otras tareas  
    - Si es así, cambia su estado a ⏳  
## El humano completa sus tareas en .tasks/HUMAN_TASKS.md  
## Al reanudar, task-coordinator:  
    - Re-lee .tasks/  
    - Detecta tareas desbloqueadas  
    - Las marca como ⏳ y las incluye en la ejecución  
```  
