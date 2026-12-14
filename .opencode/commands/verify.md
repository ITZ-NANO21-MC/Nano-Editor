---
description: Compuerta única de verificación express (tests, lint, seguridad e higiene) con veredicto ✅/❌ y clasificación de riesgo.
---

Ejecuta la **verificación express** del proyecto actual y devuelve un veredicto corto. **No modifiques archivos ni instales dependencias.**

Argumentos: $ARGUMENTS (opcional: `--quick` omite auditoría de dependencias y E2E; `--full` los incluye).

## Compuertas

1. Detectar el stack y los comandos reales desde `.context/PATTERNS.md`, `.context/CONTEXT.md` o los archivos de configuración (`pyproject.toml`, `package.json`, `requirements.txt`). Usar el entorno virtual del proyecto si existe.
2. Ejecutar solo lo que esté disponible:
   - **Tests**: el runner detectado (`python -m pytest -q`, `npm test -- --runInBand`, …).
   - **Lint**: el configurado (`python -m ruff check .`, `npx eslint .`, …).
   - **Seguridad**: SAST de severidad media+ (`python -m bandit -q -ll -r <dirs>` o equivalente) y búsqueda de secretos en `git diff` y `git diff --cached`.
   - **Higiene**: `git diff --check`.
   - **Opcional `--full`**: auditoría de dependencias (`python -m pip_audit -r requirements.txt`, `npm audit --audit-level=high`).
3. Si una herramienta no está instalada, **no la instales**: marca esa compuerta como `NO DISPONIBLE` y dilo explícitamente.

## Salida (máximo 10 líneas)

```
VERIFICACIÓN: ✅ | ❌
Tests: ✅ N passed / ❌ N failed / NO DISPONIBLE
Lint: ✅ | ❌ | NO DISPONIBLE
Seguridad: ✅ | ❌ | NO DISPONIBLE
Higiene: ✅ | ❌
Dependencias: ✅ | ❌ | OMITIDA

Riesgo: BAJO | MEDIO | ALTO — <motivo en una línea>
Fallos a corregir: <lista corta o "ninguno">
```

## Reglas de riesgo (compartidas con `/deliver` y `security-check`)

- **BAJO** — documentación, tests, renombrados, cambios cosméticos de UI, lecturas, ejecución de suites dentro del workspace. Sin confirmación.
- **MEDIO** — lógica de negocio, cambios de API, migraciones, cambio de layout/UI, enrutamiento entre backends, refactors multiarchivo. Se ejecuta y se reporta; no interrumpe al humano.
- **ALTO** — secretos/credenciales, configuración global (`~/.config/**`), borrado o sobrescritura fuera del workspace, `shell=True`/subprocess sin allowlist, `git push --force`, reescritura de historial, `git commit --no-verify`, cambios de autenticación/autorización o dependencias nuevas. **Requiere aprobación explícita del humano aunque todo esté en verde.**

Si una compuerta falla, devuelve ❌ con la corrección concreta. **Nunca** presentes ✅ si alguna compuerta está en rojo o no se pudo ejecutar.
