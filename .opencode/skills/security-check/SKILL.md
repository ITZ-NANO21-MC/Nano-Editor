---
name: security-check
description: Clasifica el riesgo de una acción antes de modificar archivos, ejecutar comandos o instalar dependencias; solo pide confirmación en riesgo ALTO.
---

# Security Check Skill

## 🎯 Cuándo se usa
Esta skill se activa **antes** de ejecutar cualquier acción que modifique archivos, ejecute comandos del sistema o instale dependencias. Los comandos que lo requieran deben invocarla explícitamente.

## 🏗️ Pasos a seguir

1. **Clasificar el riesgo** de la acción usando la tabla siguiente.
2. **Mostrar un resumen corto**: archivos a crear/modificar/eliminar, comandos a ejecutar, dependencias a instalar y el riesgo asignado con su motivo (una línea).
3. **Actuar según el riesgo**:
   - `BAJO` → continuar **sin preguntar**; dejar constancia en el dossier de `/deliver`.
   - `MEDIO` → continuar **sin bloquear**; avisar en una línea y dejar constancia en el dossier.
   - `ALTO` → preguntar: `"¿Deseas continuar con esta acción de riesgo ALTO? (s/n)"`. Solo `s`, `S`, `si` o `Sí` continúan; cualquier otra respuesta cancela con `❌ Operación cancelada por el usuario.`
4. **Flags `--yes` / `-y`**: omiten la confirmación de BAJO y MEDIO. **Nunca** omiten la de ALTO: esa exige que el usuario autorice explícitamente esa acción concreta en su mensaje.

## 📊 Tabla de riesgo (idéntica a `/verify` y `/deliver`)

| Riesgo | Incluye | Confirmación |
| :--- | :--- | :--- |
| **BAJO** | Documentación, tests, renombrados, cambios cosméticos de UI, lecturas, ejecución de suites dentro del workspace | No |
| **MEDIO** | Lógica de negocio, cambios de API, migraciones, cambio de layout/UI, enrutamiento entre backends, refactors multiarchivo | No (aviso) |
| **ALTO** | Secretos/credenciales, configuración global (`~/.config/**`), borrado o sobrescritura fuera del workspace, `shell=True`/subprocess sin allowlist, `git push --force`, reescritura de historial, `git commit --no-verify`, cambios de autenticación/autorización, dependencias nuevas | **Sí, siempre** |

## 📤 Formato de salida

- BAJO / MEDIO: `✅ Riesgo <X>. Procediendo. <motivo en una línea>`
- ALTO confirmado: `✅ Confirmado (riesgo ALTO). Procediendo.`
- Cancelado: `❌ Operación cancelada por el usuario.` y detener la ejecución.

## 🔄 Integración

- `/verify` usa esta misma tabla para clasificar el riesgo de la verificación.
- `/deliver` incluye el riesgo en el dossier y bloquea el veredicto `LISTO` si es ALTO sin aprobación.
- `workflow-enforcer` prohíbe marcar una tarea como completada sin el dossier y sin esta clasificación.
