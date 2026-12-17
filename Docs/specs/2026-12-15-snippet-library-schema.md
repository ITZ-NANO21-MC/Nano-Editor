# Esquema de la biblioteca de snippets (2026-12-15)

## Estado actual

Los snippets integrados **no están bytecodeados ni escritos a mano en el código**.
El motor (`core/snippets/snippet_manager.py`, `snippet_library.py`,
`snippet_variables.py`) solo contiene la lógica genérica: parseo de
placeholders, sustitución, carga y filtrado. El contenido vive en archivos
JSON separados:

```
core/snippets/library/
├── python.json          ├── bash.json            ├── json.json
├── javascript.json      ├── sql.json             ├── markdown.json
├── typescript.json      ├── yaml.json            ├── php.json
├── java.json            ├── csharp.json          ├── kotlin.json
├── c.json               ├── swift.json           ├── ruby.json
├── cpp.json             ├── lua.json             ├── jsx.json
├── go.json              ├── vue.json             ├── dockerfile.json
├── rust.json            └── gitignore.json
├── html.json
└── css.json
```

`SnippetManager.load_builtin()` → `install_builtin_snippets()` lee todos los
`*.json` de esa carpeta al arrancar. No hace falta tocar Python para añadir
snippets: basta con editar o crear un JSON.

## Estructura del JSON

Un objeto con `snippets` (objeto) y `language` (opcional). El disparador que
ve el usuario es `prefix` (o, si no está, la clave del objeto), y es lo que
filtra el popup. Como alternativa
se admite un mapa plano `prefijo → definición` sin la clave `snippets`; en ese
caso el lenguaje se toma del parámetro, del campo `language` o del nombre del
archivo.

```json
{
  "language": "python",
  "snippets": {
    "def": {
      "body": "def ${1:name}(${2:args}):\n    $0",
      "description": "Definición de función"
    },
    "main": {
      "body": "if __name__ == '__main__':\n    $0",
      "description": "Punto de entrada principal"
    }
  }
}
```

### Campos

| Campo | Tipo | Obligatorio | Descripción |
|---|---|---|---|
| `language` | string | no | Identificador del lenguaje. Si falta, se usa el nombre del archivo (`python.json` → `python`). |
| `snippets` | object | sí | Mapa `prefijo → definición`. La clave es lo que escribes y lo que filtra el popup. |
| `snippets.<clave>.prefix` | string | no | Disparador real. Si falta, se usa la clave del objeto. Tiene prioridad sobre la clave. |
| `snippets.<clave>.body` | string | sí | Texto a insertar. Admite placeholders (ver abajo). No puede estar vacío. |
| `snippets.<clave>.description` | string | no | Texto descriptivo mostrado en el popup de snippets. |
| `snippets.<clave>.language` | string | no | Sobrescribe el lenguaje por defecto solo para ese snippet; útil en bibliotecas mixtas. |

También se admite la forma corta `"prefijo": "texto"` cuando solo se
necesita el cuerpo. Las entradas individuales inválidas (prefijo vacío,
cuerpo vacío o tipo inesperado) se ignoran con un aviso en el log y no rompen
el arranque. En cambio, un JSON malformado o un `snippets` que no sea objeto
provoca `ValueError`/`JSONDecodeError`; conviene validar el archivo antes de
copiarlo a `library/`.

### Placeholders (sintaxis VS Code)

| Marcador | Significado |
|---|---|
| `$0` | Posición final del cursor tras expandir. |
| `$1`, `$2`, … | Tabstops numerados; `Tab` salta entre ellos. |
| `${1:nombre}` | Tabstop con texto por defecto `nombre` (se selecciona al llegar). |
| `$TM_FILENAME`, `$TM_CURRENT_LINE`, … | Variables contextuales soportadas por `build_snippet_context`. |
| `\n` | Salto de línea dentro del string JSON (escapado). |

## Lenguajes que deben ir

Los **25 lenguajes** con biblioteca propia (nombre de archivo = identificador):

| Archivo | `language` | Extensiones mapeadas |
|---|---|---|
| `python.json` | `python` | `.py` |
| `javascript.json` | `javascript` | `.js` |
| `typescript.json` | `typescript` | `.ts` |
| `java.json` | `java` | `.java` |
| `c.json` | `c` | `.c`, `.h` |
| `cpp.json` | `cpp` | `.cpp`, `.cc`, `.cxx`, `.hpp` |
| `go.json` | `go` | `.go` |
| `rust.json` | `rust` | `.rs` |
| `html.json` | `html` | `.html`, `.htm` |
| `css.json` | `css` | `.css` |
| `bash.json` | `bash` | `.sh`, `.bash` |
| `sql.json` | `sql` | `.sql` |
| `json.json` | `json` | `.json` |
| `markdown.json` | `markdown` | `.md`, `.markdown` |
| `yaml.json` | `yaml` | `.yaml`, `.yml` |
| `php.json` | `php` | `.php` |
| `csharp.json` | `csharp` | `.cs` |
| `kotlin.json` | `kotlin` | `.kt`, `.kts` |
| `swift.json` | `swift` | `.swift` |
| `ruby.json` | `ruby` | `.rb` |
| `lua.json` | `lua` | `.lua` |
| `jsx.json` | `jsx` | `.jsx`, `.tsx` (React/TSX) |
| `vue.json` | `vue` | `.vue` |
| `dockerfile.json` | `dockerfile` | nombre `Dockerfile`, `Dockerfile.*` |
| `gitignore.json` | `gitignore` | nombre `.gitignore` |

Además está el ámbito global `global` (`GLOBAL_SCOPE`), para snippets que
deben aparecer en cualquier lenguaje. Se activa creando `library/global.json`
con `"language": "global"`. `show_snippet_completions()` siempre añade los
snippets globales a los del lenguaje activo.

`language_from_path()` traduce la extensión del archivo abierto al
identificador y comprueba primero los nombres especiales (`Dockerfile`,
`.gitignore`). `.jsx` y `.tsx` se resuelven a `jsx` para mostrar los snippets
de hooks/componentes. Si no hay archivo o la extensión es desconocida se usa
`python` por defecto.

## Snippets del usuario y de VS Code

- **Por workspace:** `<raíz>/.nano/snippets/*.json`, con el mismo esquema.
  Se recargan solos cuando cambia el workspace (`WORKSPACE_CHANGED`).
- **Importados:** `Importar snippets de VSCode` acepta `*.code-snippets`; el
  importador (`vscode_importer.py`) traduce `prefix`, `body`, `description` y
  `scope` al mismo formato interno.

## Cómo entregar nuevos snippets

Envía un JSON por lenguaje siguiendo la tabla anterior, o un único bloque
indicando el `language` de cada uno. Con solo copiar el archivo a
`core/snippets/library/` los snippets quedan disponibles sin cambios de código.
Para añadirlos al repo: edita el JSON, ejecuta
`pytest tests/test_snippet_library.py tests/test_snippet_popup.py -q` y se
puede commitear con `feat(snippets): ...`.
