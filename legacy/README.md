# Legacy Versions - NanoEditor

Snapshot histórico de versiones antiguas (v1 y v2) archivado para referencia.
**No forma parte del código activo y no recibe mantenimiento.**

## 📦 Contenido

### v1.0 (GUI clásica)

| Archivo | Descripción |
|---------|-------------|
| `editor_view.py` (312 líneas) | GUI original con menú tradicional de tkinter |
| `main.py` (38 líneas) | Entry point v1.0 |
| `file_tree.py` (84 líneas) | Explorador con `ttk.Treeview` (autocontenido) |
| `run.sh` | Lanzador v1.0 |

**Características v1.0:**
- Editor básico con syntax highlighting
- Menú tradicional tkinter
- File tree simple
- Panel Gemini básico

### v2.0 (Multi-tab + Terminal)

| Archivo | Descripción |
|---------|-------------|
| `editor_view_v2.py` (403 líneas) | GUI con pestañas y terminal |
| `main_v2.py` (39 líneas) | Entry point v2.0 |
| `run_v2.sh` | Lanzador v2.0 |

**Características v2.0:**
- Sistema multi-tab
- Terminal integrado
- Gemini panel mejorado
- Goto definition (F12)
- Búsqueda en proyecto

### v3.0 (archivado, incompleto)

| Archivo | Descripción |
|---------|-------------|
| `run_v3.sh` | Lanzador que apuntaba a `editor_view_v3.py` |

> ⚠️ `editor_view_v3.py` fue eliminado durante la refactorización modular de v4.0.
> `run_v3.sh` quedó como archivo huérfano, sin destino válido.

## ⚠️ Estado de los lanzadores

Los scripts `run.sh`, `run_v2.sh` y `run_v3.sh` **no funcionan en la estructura actual**:

- `run.sh` / `run_v2.sh` invocan `./env/bin/python3`, pero **no existe un entorno virtual dentro de `legacy/`** (el venv se crea en la raíz con `scripts/setup_env.sh`).
- `run_v3.sh` apunta a `editor_view_v3.py`, que ya no existe.
- Los snapshots legacy **importan paquetes del proyecto actual** (`core/`, `ui/`, `ai/`, `navigation/`, `terminal/`), por lo que **no son autocontenidos**: para ejecutarlos, la raíz del repositorio debe estar en `sys.path`.

Estos archivos se conservan solo con fines históricos y de consulta.

## 🚀 Ejecución (referencia)

No están pensados para ejecutarse. Si deseas hacerlo desde la raíz del repositorio con el `env/` activado:

```bash
python3 legacy/main.py      # v1.0
python3 legacy/main_v2.py   # v2.0
```

## 🔄 Versión actual

La versión recomendada es **NanoEditor v4.0 (Modular Edition)**:

- **Entry point:** `main.py` (raíz del proyecto)
- **Ejecución:** `./scripts/run.sh`
- **Arquitectura:** `core/`, `ui/`, `ai/`, `navigation/`, `terminal/`

Incluye todas las características de v1/v2/v3 y más. Consulta el [README principal](../README.md).
