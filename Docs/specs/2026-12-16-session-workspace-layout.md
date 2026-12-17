# Diseño de sesión y workspace por proyecto (2026-12-16)

## Problema

- `App._init_components()` añadía `os.getcwd()` como workspace. Al lanzar el
  editor desde el repo de NanoEditor, el explorador y las herramientas apuntaban
  a ese directorio.
- `SessionManager.session_path` deriva de `folders[0]`: cada carpeta abierta
  como workspace generaba un `.nano/session.json` distinto, y abrir `.nano`
  como workspace generaba `.nano/.nano/session.json`.
- La definición del workspace solo se guardaba cuando el usuario pulsaba
  «Save Workspace As...», en una ruta arbitraria.

## Layout acordado

```
<proyecto>/
└── .nano/
    ├── session.json     # único archivo de sesión del proyecto
    └── workspace.json   # {"folders": ["<proyecto>", ...]}

~/.nano-editor/
└── last_workspace.json  # {"last_workspace": "<proyecto>"}  (puntero global)
```

## Reglas

1. **Raíz del proyecto** = `workspace_manager.folders[0]`. Si ese folder es
   `.nano`, se usa su padre (evita `.nano/.nano/session.json`).
2. **Un solo `session.json` por proyecto**: `session_path` y `workspace_path`
   se derivan de esa raíz. Cambiar de subcarpeta dentro del workspace no crea
   otra sesión.
3. **Arranque**: `App.__init__` crea `WorkspaceManager` y `SessionManager` y
   llama a `restore_workspace()` **antes** de construir paneles. Se aplica
   `last_workspace.json` y, si existe, se carga `workspace.json` del proyecto.
   Después (500 ms) se restauran pestañas, cursor y panel visible desde
   `session.json`.
4. **Sin último workspace**: no se añade ninguna carpeta. El file tree queda
   vacío con la opción de abrir carpeta; nunca se usa el directorio de la app
   como fallback. Las rutas internas usan `~/.nano-editor` como valor neutro.
5. **Guardado**: `save_session()` escribe `session.json`, el puntero global
   `last_workspace.json` y `workspace.json` junto a él.

## Migración

En `~/Documentos/Arquitectura_patrones/` los 5 `session.json` anteriores se
respaldaron en `.nano/_backup-sessions-2026-12-16/`; el de
`Mantenimiento_de_Equipos` (el activo) se consolidó en la raíz y se creó
`.nano/workspace.json` con el proyecto como workspace único.
