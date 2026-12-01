# Manual de Usuario: Colaboración & Testing (v4.0)

Funcionalidades de control de calidad y testing integrado en el editor.

## ✅ Funcionalidades implementadas

- [x] **Suite automatizada:** 214 tests en 21 archivos (ver `Docs/TESTING_GUIDE.md`).
- [x] **Event Bus:** sincronización interna desacoplada.
- [x] **Test Explorer:** descubre tests de pytest en `<workspace>/tests`, los muestra en árbol fichero/clase/test y permite ejecutar todos, uno seleccionado o detener la ejecución.
- [x] **Visualización de cobertura:** `Run → Coverage` genera `.nano/coverage.json` y resalta líneas cubiertas/no cubiertas del fichero abierto.

## 🚀 Uso desde la GUI

1. Abre el **Test Explorer** con el icono de matraz o **Run → Test Explorer**.
2. **Refrescar** vuelve a descubrir los tests.
3. **Run all** ejecuta toda la suite; **Run selected** ejecuta el elemento seleccionado; **Stop** cancela.
4. Los resultados se actualizan en vivo: verde (passed), rojo (failed/error), amarillo (skipped).
5. **Run → Coverage** muestra la cobertura del fichero abierto (requiere `coverage.py` instalado).

También puedes seguir usando pytest desde la terminal; el Test Explorer es un envoltorio, no un reemplazo.

## 🛠️ Próximos pasos (pendiente)

- [ ] **Edición en Tiempo Real:** varias personas editando el mismo archivo (WebSockets).
- [ ] **Chat de Equipo:** comunicación directa dentro del editor.
- [ ] **Persistencia del histórico** de ejecuciones y configuración del runner (T-035).
- [ ] **CI/CD** con GitHub Actions (T-034/T-035 y plan de testing).
