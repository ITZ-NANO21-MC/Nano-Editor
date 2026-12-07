# 🛠️ Catálogo de Tools y Funcionalidades para Paridad Agéntica

Para que Nano-Editor funcione como un agente autónomo (estilo Antigravity), se deben implementar las siguientes capas tecnológicas, herramientas y cambios en la interfaz.

---

## 1. Capa de Herramientas (The Toolbelt)
Estas son las funciones que el LLM podrá invocar mediante JSON. Cada una requiere un "Handler" en el backend de Nano-Editor.

### 📂 Gestión de Archivos y Sistema
*   [x] **`view_file(path, start_line, end_line)`**: Implementado como `fs_read_file` (lee archivo completo).
*   [x] **`list_dir(path)`**: Explorar la estructura de carpetas.
*   [x] **`write_to_file(path, content)`**: Crear archivos nuevos con código generado (implementado como `fs_write_file`).
*   [x] **`replace_file_content(path, target_text, replacement_text)`**: Realizar ediciones precisas en archivos existentes sin reescribirlos enteros.
*   [x] **`find_by_name(pattern)`**: Buscar archivos por nombre en todo el workspace.
*   [x] **`grep_search(query)`**: Buscar texto dentro de los archivos.

### 🖥️ Ejecución y Control
*   [x] **`run_command(command)`**: Ejecutar comandos en la terminal integrada (ej. `pytest`, `npm start`, `python script.py`). Ahora de forma asíncrona.
*   [x] **`command_status(command_id)`**: Consultar si un comando de larga duración ya terminó y ver su salida acumulada sin bloquear al agente.
*   [x] **`send_command_input(command_id, input)`**: Interactuar con procesos que piden datos (como confirmar [y/N] o insertar nombres).

### 🌐 Investigación y Visión
*   [x] **`search_web(query)`**: Buscar soluciones con Tavily (`SEARCH_API_KEY`).
*   [x] **`read_url_content(url)`**: Leer documentación pública con validación SSRF.
*   [x] **`code_review(path, focus)`**: Revisar un archivo con contexto mínimo y secretos redactados.
*   [x] **`browser_action(action_type, params)`**: Descartada por T-H104 (sin Playwright).

---

## 2. Funcionalidades de Orquestación (The Brain)
No son herramientas aisladas, sino cambios en cómo la IA procesa la información.

*   **Bucle de Pensamiento (CoT - Chain of Thought)**: La IA debe generar una sección de "Pensamiento" antes de cada acción para razonar el *porqué* de lo que va a hacer.
*   [x] **Gestión de Tareas Complejas**: Capacidad de dividir un requerimiento de usuario en sub-tareas mediante la herramienta `update_task_plan`.
*   [x] **Memoria de Sesión de Tarea**: El agente usa `.nano/agent_task.md` para anotar qué ha hecho y qué falta por hacer.

---

## 3. Cambios en la Interfaz de Usuario (The UI/UX)
Para que el usuario pueda supervisar al agente sin sentirse abrumado.

*   **Panel de Progreso Agéntico**: Una vista lateral que muestre en qué paso está la IA (ej. "🔍 Investigando archivos", "✍️ Escribiendo login.py", "🧪 Ejecutando tests").
*   **Sistema de Aprobación de Comandos**: Cuando la IA quiera ejecutar un comando en la terminal o escribir un archivo, debe aparecer un prompt visual:
    *   `[ Aprobar ]` `[ Editar ]` `[ Rechazar ]`
*   **Visor de Artefactos**: Pestañas especiales para ver documentos de planificación (`implementation_plan.md`) o reportes de progreso generados por la IA.
*   **Notificaciones de Salida**: Un sistema para que la IA "toque el hombro" al usuario mediante la tool `notify_user` cuando necesite una decisión humana.

---

## 4. Contexto Pasivo (The Eyes)
Información que se envía en **cada** prompt sin que el usuario la escriba:
*   Proyecto abierto actual.
*   Archivos actualmente visibles en las pestañas.
*   Posición exacta del cursor.
*   Errores recientes en la terminal o logs de Python.

---

### 📝 Resumen de Implementación
Para lograr esto, Nano-Editor debe evolucionar su `AIProvider` actual para que no solo devuelva texto, sino que sea un **Runtime de Funciones**. Es decir, que sepa parsear las etiquetas de herramientas de la IA y ejecutarlas de forma segura en el sistema operativo del usuario.
