"""
AI Tools Registry
Defines the tools (functions) that the AI Agent can execute.
"""
import os
import subprocess
import json
import uuid
import threading
import fnmatch
from typing import Dict, Any, List, Callable, Optional
from config import config
from logger import logger
from event_bus import event_bus, Events
from ai.artifacts import ARTIFACT_NAMES
from ai.bug_detector import detect_terminal_bug
from ai.code_reviewer import review_code as run_code_review
from ai.bug_explainer import explain_bug
from ai.snippet_generator import generate_snippet, save_snippet
from ai.task_plan import TaskPlan, TaskStep, plan_path, save_plan
from ai.url_reader import read_url_content as run_read_url_content
from ai.web_search import search_web as run_web_search

class ToolRegistry:
    """Registry for AI-callable tools."""
    
    def __init__(self, subscribe_to_events: bool = True):
        self._tools: Dict[str, Callable] = {}
        self._schemas: List[Dict[str, Any]] = []
        self.workspace_root: str = os.getcwd()
        self.active_processes: Dict[str, subprocess.Popen] = {}
        self.process_outputs: Dict[str, str] = {}
        self._subscribed = False

        # Bug #5: keep the tools' working directory in sync with the terminal
        # and the active workspace via the EventBus.
        if subscribe_to_events:
            event_bus.subscribe(Events.CWD_CHANGED, self._on_cwd_changed)
            event_bus.subscribe(Events.WORKSPACE_CHANGED, self._on_workspace_changed)
            self._subscribed = True
        
        # Register basic tools
        self.register_tool(
            name="fs_read_file",
            func=self.fs_read_file,
            description="Read the contents of a file.",
            parameters={
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Absolute path to the file"}
                },
                "required": ["path"]
            }
        )
        
        self.register_tool(
            name="list_dir",
            func=self.list_dir,
            description="List contents of a directory. Returns both files and subdirectories.",
            parameters={
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Absolute path to the directory"}
                },
                "required": ["path"]
            }
        )
        
        self.register_tool(
            name="find_by_name",
            func=self.find_by_name,
            description="Robustly search for files or directories by name matching a glob pattern (e.g., '*.py', '*auth*') within the workspace.",
            parameters={
                "type": "object",
                "properties": {
                    "pattern": {"type": "string", "description": "Glob pattern to match file names"}
                },
                "required": ["pattern"]
            }
        )
        
        self.register_tool(
            name="update_task_plan",
            func=self.update_task_plan,
            description="Create or update the long-term agent task plan. ALWAYS use this at the beginning of a multi-step project to plan out the steps, and call it again whenever you complete a step.",
            parameters={
                "type": "object",
                "properties": {
                    "title": {"type": "string", "description": "Main task or project title"},
                    "description": {"type": "string", "description": "Brief context of what is being built"},
                    "steps": {
                        "type": "array",
                        "description": "List of steps required. Every time you update, you must provide the FULL list of steps again, with their updated statuses.",
                        "items": {
                            "type": "object",
                            "properties": {
                                "id": {"type": "string", "description": "Step number or ID (e.g., '1', 'setup')"},
                                "title": {"type": "string", "description": "Short title of the step"},
                                "status": {"type": "string", "description": "Must be ONE of: 'pending', 'in_progress', 'completed'"}
                            },
                            "required": ["id", "title", "status"]
                        }
                    }
                },
                "required": ["title", "description", "steps"]
            }
        )
        
        self.register_tool(
            name="notify_user",
            func=self.notify_user,
            description="Show a non-blocking notification to the user in the UI. Use for progress or important notices without interrupting the task.",
            parameters={
                "type": "object",
                "properties": {
                    "message": {"type": "string", "description": "Short message to display"},
                    "type": {
                        "type": "string",
                        "enum": ["info", "success", "warning", "error"],
                        "description": "Visual style of the notification",
                    },
                },
                "required": ["message"],
            }
        )

        self.register_tool(
            name="detect_terminal_bug",
            func=self.detect_terminal_bug,
            description="Analyze terminal output and return a structured bug report (kind, message, file, line, evidence). Use after failed commands.",
            parameters={
                "type": "object",
                "properties": {
                    "output": {"type": "string", "description": "Terminal output to analyze"}
                },
                "required": ["output"],
            }
        )

        self.register_tool(
            name="explain_terminal_error",
            func=self.explain_terminal_error,
            description="Explain a failed terminal output in plain language with suggested next actions.",
            parameters={
                "type": "object",
                "properties": {
                    "output": {"type": "string", "description": "Terminal output to analyze and explain"}
                },
                "required": ["output"],
            }
        )

        self.register_tool(
            name="create_snippet",
            func=self.create_snippet,
            description="Generate a reusable code snippet with AI and save it in the workspace library.",
            parameters={
                "type": "object",
                "properties": {
                    "description": {"type": "string", "description": "What the snippet should do"},
                    "language": {"type": "string", "description": "Target language, e.g. python"},
                    "prefix": {"type": "string", "description": "Optional trigger prefix"},
                },
                "required": ["description"],
            }
        )

        self.register_tool(
            name="search_web",
            func=self.search_web,
            description="Search the web with Tavily using a short query. Returns titles, URLs and snippets as untrusted data.",
            parameters={
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Short search query"},
                    "max_results": {
                        "type": "integer",
                        "description": "Maximum number of results (1-10)",
                    },
                },
                "required": ["query"],
            }
        )

        self.register_tool(
            name="read_url_content",
            func=self.read_url_content,
            description="Fetch a public URL and return its readable text as untrusted data. No scripts or local network access.",
            parameters={
                "type": "object",
                "properties": {
                    "url": {"type": "string", "description": "Public http/https URL"},
                    "max_chars": {
                        "type": "integer",
                        "description": "Maximum characters of text to return (500-12000)",
                    },
                },
                "required": ["url"],
            }
        )

        self.register_tool(
            name="code_review",
            func=self.code_review,
            description="Review a workspace file with AI using minimal context and secret redaction.",
            parameters={
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Workspace file path to review"},
                    "focus": {"type": "string", "description": "Optional review focus"},
                },
                "required": ["path"],
            }
        )

        self.register_tool(
            name="grep_search",
            func=self.grep_search,
            description="Search for a text pattern or regex within a directory. Useful for finding function definitions or usages.",
            parameters={
                "type": "object",
                "properties": {
                    "directory": {"type": "string", "description": "Absolute path to search within"},
                    "query": {"type": "string", "description": "Text or regex pattern to search for"}
                },
                "required": ["directory", "query"]
            }
        )
        
        self.register_tool(
            name="replace_file_content",
            func=self.replace_file_content,
            description="Replace a specific block of text in a file with new content. The target text must exactly match the file's content.",
            parameters={
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Absolute path to the file"},
                    "target_text": {"type": "string", "description": "Exact text block to replace. Must include exact spacing."},
                    "replacement_text": {"type": "string", "description": "New text to insert"}
                },
                "required": ["path", "target_text", "replacement_text"]
            }
        )
        
        self.register_tool(
            name="fs_write_file",
            func=self.fs_write_file,
            description="Write content to a file. Overwrites if exists.",
            parameters={
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Absolute path to the file"},
                    "content": {"type": "string", "description": "Text content to write"}
                },
                "required": ["path", "content"]
            }
        )
        
        self.register_tool(
            name="terminal_run",
            func=self.terminal_run,
            description="Run a shell command asynchronously in the background. Returns a command_id immediately.",
            parameters={
                "type": "object",
                "properties": {
                    "command": {"type": "string", "description": "Shell command to execute"}
                },
                "required": ["command"]
            }
        )
        
        self.register_tool(
            name="command_status",
            func=self.command_status,
            description="Get the status and cumulative output of a background command using its command_id.",
            parameters={
                "type": "object",
                "properties": {
                    "command_id": {"type": "string", "description": "The ID of the command"}
                },
                "required": ["command_id"]
            }
        )
        
        self.register_tool(
            name="send_command_input",
            func=self.send_command_input,
            description="Send text input (stdin) to a running background command.",
            parameters={
                "type": "object",
                "properties": {
                    "command_id": {"type": "string", "description": "The ID of the command"},
                    "input_text": {"type": "string", "description": "The text to write, ending with a newline if executing."}
                },
                "required": ["command_id", "input_text"]
            }
        )

    def register_tool(self, name: str, func: Callable, description: str, parameters: Dict[str, Any]):
        """Register a new tool with its JSON schema. Replaces if already exists."""
        self._tools[name] = func
        
        # Remove existing schema with same name to avoid duplicates
        self._schemas = [s for s in self._schemas if s.get("function", {}).get("name") != name]
        
        schema = {
            "type": "function",
            "function": {
                "name": name,
                "description": description,
                "parameters": parameters
            }
        }
        self._schemas.append(schema)
        logger.info(f"Tool registered: {name}")

    def list_tools(self) -> list[dict]:
        """Devolver las tools registradas como esquemas simples para MCP."""
        return [
            {
                "name": item.get("function", {}).get("name", ""),
                "description": item.get("function", {}).get("description", ""),
                "inputSchema": item.get("function", {}).get("parameters", {}),
            }
            for item in self._schemas
        ]

    def set_workspace_root(self, path: str) -> bool:
        """Update the base directory used to resolve relative tool paths (Bug #5)."""
        if not path:
            return False
        abs_path = os.path.abspath(path)
        if not os.path.isdir(abs_path):
            return False
        if abs_path != self.workspace_root:
            logger.info(f"ToolRegistry workspace_root -> {abs_path}")
        self.workspace_root = abs_path
        return True

    def _on_cwd_changed(self, cwd: str) -> None:
        """Terminal changed directory: follow it."""
        self.set_workspace_root(cwd)

    def _on_workspace_changed(self, folders: list) -> None:
        """Workspace folders changed: default to the first root folder."""
        if folders:
            self.set_workspace_root(folders[0])

    def dispose(self) -> None:
        """Unsubscribe from events (used in tests / teardown)."""
        if self._subscribed:
            event_bus.unsubscribe(Events.CWD_CHANGED, self._on_cwd_changed)
            event_bus.unsubscribe(Events.WORKSPACE_CHANGED, self._on_workspace_changed)
            self._subscribed = False

    def get_tool_schemas(self) -> List[Dict[str, Any]]:
        """Get the list of tool schemas for the AI model."""
        return self._schemas

    def execute_tool(self, name: str, arguments: Dict[str, Any]) -> str:
        """Execute a tool by name with arguments."""
        if name not in self._tools:
            return f"❌ Error: Tool '{name}' not found."
        
        try:
            logger.info(f"Executing tool: {name} with args: {arguments}")
            return self._tools[name](**arguments)
        except Exception as e:
            logger.error(f"Tool execution error ({name}): {e}")
            return f"❌ Error executing {name}: {str(e)}"

    # --- Tool Implementations ---

    def _resolve_path(self, path: str) -> str:
        """Resolve relative paths to absolute using workspace_root instead of CWD."""
        if not os.path.isabs(path):
            return os.path.abspath(os.path.join(self.workspace_root, path))
        return path

    def fs_read_file(self, path: str) -> str:
        try:
            path = self._resolve_path(path)
            if not os.path.exists(path):
                return f"❌ Error: File not found: {path}"
            with open(path, 'r', encoding='utf-8') as f:
                return f.read()
        except Exception as e:
            return f"❌ Error reading file: {e}"

    def list_dir(self, path: str) -> str:
        try:
            path = self._resolve_path(path)
            if not os.path.exists(path):
                return f"❌ Error: Directory not found: {path}"
            items = os.listdir(path)
            # Add type (file/dir) to output
            output = []
            for item in items:
                full_path = os.path.join(path, item)
                type_str = "<DIR>" if os.path.isdir(full_path) else "<FILE>"
                output.append(f"{type_str} {item}")
            return "\n".join(output)
        except Exception as e:
            return f"❌ Error listing directory: {e}"

    def find_by_name(self, pattern: str) -> str:
        """Search for files in the workspace matching a glob pattern."""
        try:
            results = []
            max_results = 100
            
            # Common ignore dirs to speed up searches
            ignore_dirs = {'.git', '__pycache__', 'node_modules', 'venv', 'env', '.pytest_cache'}
            
            for root, dirs, files in os.walk(self.workspace_root):
                # Prune ignored directories
                dirs[:] = [d for d in dirs if d not in ignore_dirs]
                
                # Check files
                for filename in files:
                    if fnmatch.fnmatch(filename, pattern):
                        # Construct a clean path relative to the workspace
                        full_path = os.path.join(root, filename)
                        rel_path = os.path.relpath(full_path, self.workspace_root)
                        results.append(f"<FILE> {rel_path}")
                        
                        if len(results) >= max_results:
                            results.append(f"... (Truncated to first {max_results} results)")
                            return "\n".join(results)
                            
                # Check directories themselves if someone searches for a dirname
                for dirname in dirs:
                    if fnmatch.fnmatch(dirname, pattern):
                        full_path = os.path.join(root, dirname)
                        rel_path = os.path.relpath(full_path, self.workspace_root)
                        results.append(f"<DIR> {rel_path}")
                        
                        if len(results) >= max_results:
                            results.append(f"... (Truncated to first {max_results} results)")
                            return "\n".join(results)
                            
            if not results:
                return f"No files found matching pattern '{pattern}'"
                
            return "\n".join(results)
        except Exception as e:
            return f"❌ Error searching by name: {e}"

    def update_task_plan(self, title: str, description: str, steps: list[dict]) -> str:
        """Create or update the agent's visible checklist in .nano/agent_task.md."""
        try:
            parsed_steps = [TaskStep.from_dict(step) for step in steps]
            plan = TaskPlan(title=str(title), description=str(description), steps=parsed_steps)
            save_plan(plan_path(self.workspace_root), plan)
            return f"✅ Successfully updated task plan at .nano/agent_task.md with {len(steps)} steps."
        except Exception as e:
            return f"❌ Error updating task plan: {e}"

    def notify_user(self, message: str, type: str = "info") -> str:
        """Emitir una notificación no bloqueante para la UI."""
        allowed = {"info", "success", "warning", "error"}
        kind = type if type in allowed else "info"
        text = str(message or "").strip()[:500]
        if not text:
            return "❌ Error: notification message is empty"
        event_bus.emit(Events.USER_NOTIFICATION, {"message": text, "type": kind})
        return f"✅ Notification ({kind}) sent to user."

    def detect_terminal_bug(self, output: str) -> str:
        """Detectar un fallo estructurado en la salida de terminal."""
        detection = detect_terminal_bug(output)
        if detection is None:
            return "✅ No se detectó ningún fallo en la salida"
        payload = detection.to_dict()
        event_bus.emit(Events.BUG_DETECTED, payload)
        return json.dumps(payload, ensure_ascii=False)

    def explain_terminal_error(self, output: str) -> str:
        """Explicar un fallo de terminal en lenguaje natural."""
        detection = detect_terminal_bug(output)
        if detection is None:
            return "✅ No hay un error que explicar en la salida"
        explanation = explain_bug(detection)
        payload = explanation.to_dict()
        event_bus.emit(Events.BUG_EXPLAINED, payload)
        return json.dumps(payload, ensure_ascii=False)

    def create_snippet(
        self,
        description: str,
        language: str = "python",
        prefix: str = "",
    ) -> str:
        """Generar y guardar un snippet con IA en la biblioteca del workspace."""
        try:
            snippet = generate_snippet(description, language, prefix)
            target = save_snippet(snippet, self.workspace_root)
            payload = {
                "prefix": snippet.prefix,
                "language": snippet.language,
                "description": snippet.description,
                "path": str(target),
            }
            event_bus.emit(Events.SNIPPET_CREATED, payload)
            return json.dumps(payload, ensure_ascii=False)
        except Exception as exc:
            return f"❌ Error creando snippet: {exc}"

    def search_web(self, query: str, max_results: int = 3) -> str:
        """Buscar en la web con Tavily."""
        return run_web_search(query, max_results)

    def read_url_content(self, url: str, max_chars: int = 6000) -> str:
        """Leer el texto de una URL pública."""
        return run_read_url_content(url, max_chars)

    def code_review(self, path: str, focus: str = "") -> str:
        """Revisar un archivo del workspace con IA."""
        result = run_code_review(path, focus, workspace_root=self.workspace_root)
        if result.startswith("{"):
            try:
                data = json.loads(result)
                event_bus.emit(
                    Events.CODE_REVIEWED,
                    {
                        "path": data.get("path", path),
                        "findings": len(data.get("findings", [])),
                    },
                )
            except (TypeError, ValueError):
                pass
        return result

    def grep_search(self, directory: str, query: str) -> str:
        try:
            directory = self._resolve_path(directory)
            if not os.path.isdir(directory):
                return f"❌ Error: Not a valid directory: {directory}"

            # Simple python-based recursive search
            results = []
            unreadable = []
            import re
            pattern = re.compile(query)

            for root, _, files in os.walk(directory):
                # Ignore common hidden/binary folders
                if any(x in root for x in [".git", "__pycache__", "venv", "env", "node_modules"]):
                    continue

                for file in files:
                    if file.endswith((".pyc", ".pyo", ".pyd", ".so", ".dll", ".exe", ".png", ".jpg")):
                        continue

                    file_path = os.path.join(root, file)
                    rel_path = os.path.relpath(file_path, directory)

                    # Read raw bytes so binary files are skipped explicitly and
                    # decoding never fails silently (Bug #4).
                    try:
                        with open(file_path, 'rb') as fb:
                            raw = fb.read()
                    except OSError as e:
                        unreadable.append(f"{rel_path}: {e}")
                        logger.warning(f"grep_search could not read {rel_path}: {e}")
                        continue

                    if b'\x00' in raw[:1024]:
                        # Binary file: skip without error.
                        continue

                    text = raw.decode('utf-8', errors='replace')
                    for i, line in enumerate(text.splitlines(), 1):
                        if pattern.search(line) or query in line:
                            results.append(f"{rel_path}:{i}:{line.strip()}")
                            if len(results) >= 50:  # Cap at 50 to avoid flooding
                                results.append("... (more results truncated) ...")
                                return self._format_grep_results(results, unreadable)

            return self._format_grep_results(results, unreadable)
        except Exception as e:
            return f"❌ Error performing search: {e}"

    @staticmethod
    def _format_grep_results(results, unreadable) -> str:
        """Join grep results and surface any unreadable files (Bug #4)."""
        if not results:
            message = "No matches found."
        else:
            message = "\n".join(results)

        if unreadable:
            shown = "; ".join(unreadable[:5])
            suffix = "" if len(unreadable) <= 5 else f" (+{len(unreadable) - 5} more)"
            message += f"\n\n⚠️ {len(unreadable)} file(s) could not be read: {shown}{suffix}"
        return message

    @staticmethod
    def _common_indent(lines: List[str]) -> str:
        """Return the whitespace prefix shared by every non-blank line."""
        indents = [ln[: len(ln) - len(ln.lstrip())] for ln in lines if ln.strip()]
        if not indents:
            return ""
        return os.path.commonprefix(indents)

    def _replace_tolerant(
        self, content: str, target_text: str, replacement_text: str
    ) -> Optional[str]:
        """
        Indentation-tolerant replacement (Bug #6).

        Matches ``target_text`` against the file ignoring leading/trailing
        whitespace on each line, then re-indents the replacement block to the
        indentation actually used in the file.
        """
        target_lines = target_text.split("\n")

        # Ignore surrounding blank lines in the target block.
        while target_lines and not target_lines[0].strip():
            target_lines.pop(0)
        while target_lines and not target_lines[-1].strip():
            target_lines.pop()
        if not target_lines:
            return None

        target_key = [ln.strip() for ln in target_lines]
        content_lines = content.split("\n")

        for start in range(len(content_lines) - len(target_lines) + 1):
            window = content_lines[start:start + len(target_lines)]
            if [ln.strip() for ln in window] == target_key:
                base_indent = window[0][: len(window[0]) - len(window[0].lstrip())]
                rep_lines = replacement_text.split("\n")
                # A trailing newline yields a phantom empty line that would
                # otherwise insert a blank line into the file.
                if replacement_text.endswith("\n") and rep_lines and rep_lines[-1] == "":
                    rep_lines.pop()
                common = self._common_indent(rep_lines)
                adjusted = [
                    ln if not ln.strip() else base_indent + ln[len(common):]
                    for ln in rep_lines
                ]
                new_lines = (
                    content_lines[:start]
                    + adjusted
                    + content_lines[start + len(target_lines):]
                )
                return "\n".join(new_lines)
        return None

    def replace_file_content(self, path: str, target_text: str, replacement_text: str) -> str:
        try:
            path = self._resolve_path(path)
            if not os.path.exists(path):
                return f"❌ Error: File not found: {path}"

            with open(path, 'r', encoding='utf-8') as f:
                content = f.read()

            # 1. Exact match.
            if target_text in content:
                if content.count(target_text) > 1:
                    return "❌ Error: target_text appears multiple times. Provide more context to make it unique."
                new_content = content.replace(target_text, replacement_text, 1)
            else:
                # 2. Newline normalization (CRLF vs LF).
                normalized_content = content.replace('\r\n', '\n')
                normalized_target = target_text.replace('\r\n', '\n')
                if normalized_target in normalized_content:
                    if normalized_content.count(normalized_target) > 1:
                        return "❌ Error: target_text appears multiple times. Provide more context to make it unique."
                    new_content = normalized_content.replace(normalized_target, replacement_text, 1)
                else:
                    # 3. Indentation-tolerant fallback (Bug #6).
                    new_content = self._replace_tolerant(content, target_text, replacement_text)
                    if new_content is None:
                        return (
                            "❌ Error: target_text was not found in the file "
                            "(even ignoring indentation). Ensure the block exists."
                        )

            with open(path, 'w', encoding='utf-8') as f:
                f.write(new_content)

            return f"✅ Block replaced successfully in {path}"
        except Exception as e:
            return f"❌ Error replacing content: {e}"

    def fs_write_file(self, path: str, content: str) -> str:
        try:
            path = self._resolve_path(path)
            parent_dir = os.path.dirname(path)
            if parent_dir:
                os.makedirs(parent_dir, exist_ok=True)
            with open(path, 'w', encoding='utf-8') as f:
                f.write(content)
            if os.path.basename(path).lower() in ARTIFACT_NAMES:
                event_bus.emit(Events.ARTIFACT_READY, path)
            return f"✅ file written: {path}"
        except Exception as e:
            return f"❌ Error writing file: {e}"

    def _read_process_output(self, proc: subprocess.Popen, cmd_id: str):
        """Background thread to capture process output without blocking."""
        def read_stream(stream):
            for line in iter(stream.readline, ''):
                if not line: break
                self.process_outputs[cmd_id] += line
        
        # Start threads to read stdout and stderr
        t1 = threading.Thread(target=read_stream, args=(proc.stdout,), daemon=True)
        t2 = threading.Thread(target=read_stream, args=(proc.stderr,), daemon=True)
        t1.start()
        t2.start()
        
        proc.wait()
        
        # Ensure we capture everything
        t1.join()
        t2.join()

    def terminal_run(self, command: str) -> str:
        try:
            cmd_id = str(uuid.uuid4())[:8]
            self.process_outputs[cmd_id] = ""
            
            proc = subprocess.Popen(
                command, 
                shell=True, 
                cwd=self.workspace_root,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE, 
                stderr=subprocess.PIPE, 
                text=True,
                bufsize=1, # Line buffered
                universal_newlines=True
            )
            
            self.active_processes[cmd_id] = proc
            
            # Start a background listener so we don't block
            threading.Thread(target=self._read_process_output, args=(proc, cmd_id), daemon=True).start()
            
            return f"✅ Command started in background. ID: {cmd_id}\nUse 'command_status' with this ID to read output."
            
        except Exception as e:
            return f"❌ Error running command: {e}"

    def command_status(self, command_id: str) -> str:
        if command_id not in self.active_processes:
            return f"❌ Error: No such command ID: {command_id}"
            
        proc = self.active_processes[command_id]
        output = self.process_outputs.get(command_id, "")
        status = "RUNNING" if proc.poll() is None else "DONE"
        
        res = f"Status: {status}\nOutput:\n{output}"
        
        # Cap extremely long outputs
        if len(res) > 20000:
             res = res[:10000] + "\n\n... [OUTPUT TRUNCATED] ...\n\n" + res[-10000:]
             
        return res

    def send_command_input(self, command_id: str, input_text: str) -> str:
        if command_id not in self.active_processes:
            return f"❌ Error: No such command ID: {command_id}"
            
        proc = self.active_processes[command_id]
        
        if proc.poll() is not None:
             return f"❌ Error: Process {command_id} is already finished."
             
        try:
            if proc.stdin:
                proc.stdin.write(input_text)
                proc.stdin.flush()
                # Also echo the input visually in output
                self.process_outputs[command_id] += f"> {input_text}"
                return f"✅ Input sent to {command_id}"
            else:
                return f"❌ Error: Process {command_id} stdin is not writable."
        except Exception as e:
            return f"❌ Error sending input: {e}"
