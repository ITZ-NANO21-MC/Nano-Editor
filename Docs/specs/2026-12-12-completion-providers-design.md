# Diseño: reemplazo de prefijo y proveedores de autocompletado

**Fecha:** 2026-12-12
**Estado:** propuesto
**Origen:** reporte del usuario sobre `claclass` y cobertura de lenguajes.

## Intención

Corregir la inserción de sugerencias (que concatena el prefijo en vez de reemplazarlo) y dotar de autocompletado útil a todos los lenguajes sin depender siempre de un LSP.

## Hallazgos

- `core/text_area.py` inserta sugerencias con `insert(INSERT, txt)`; `core/completion_popup.py:75` igual. El popup de snippets sí borra el prefijo (`_insert_snippet`).
- Jedi (`jedi.Script`) solo da semántica de Python.
- Hoy existen: `Ctrl+Space` (Jedi), `Ctrl+L` (IA), `Ctrl+Shift+Space` (snippets) y ghost text.

## Decisiones

1. **T-099** Función `_replace_current_prefix(text)` en `CodeEditor`: calcula `_current_word_prefix()`, borra ese rango y inserta. La usan Jedi, IA, snippets y ghost text.
2. **T-100** Proveedor estático: `completion_providers/keywords.json` por lenguaje (C, C++, CSS, Go, HTML, Java, JS, Python, Rust, TS), con keywords + snippets; se combo con Jedi en Python y con la biblioteca de snippets. Sin procesos.
3. **T-101** Adaptador LSP opcional: `core/lsp_client.py` con JSON-RPC por stdio, servidores configurables por extensión (`pyright`, `tsserver`, `gopls`, `rust-analyzer`, `clangd`), activación por Settings y arranque bajo demanda; apagado al cerrar workspace.

## No objetivos

- No reemplazar Jedi.
- No exigir servidores LSP instalados: son opcionales.
- No cambiar los atajos existentes (salvo lo que ya cubre T-094).

## Arquitectura

```
Ctrl+Space
   ├── Python → Jedi
   ├── Keywords JSON (todos los idiomas)  ← T-100
   └── LSP opcional si está activo         ← T-101
                 │
                 ▼
     _replace_current_prefix()  ← T-099
                 │
                 ▼
        editor sin "claclass"
```

## Verificación

- Test `cla` + `class` → `class` en los cuatro caminos.
- Test de provider JSON para un lenguaje no Python.
- Test de `LspClient` con servidor falso (initialize, completion, shutdown).
- UI smoke con DISPLAY.
