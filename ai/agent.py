"""
AI Agent Logic (The Brain)
Implements the ReAct loop (Reasoning + Acting) for autonomous tasks.
"""
import inspect
import json
import os
import re
import traceback
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Callable
from ai.backend import is_opencode_backend
from config import config
from logger import logger
from ai.bug_detector import detect_terminal_bug
from ai.bug_explainer import explain_bug
from ai.client import AIClient
from ai.methodology_bundle import install_bundle
from ai.sdd_catalog import build_methodology_context
from ai.command_dispatcher import list_commands, resolve_command
from ai.task_plan import append_activity, ensure_plan, mark_all_completed, plan_context
from ai.tools import ToolRegistry
import ai.prompts as ai_prompts
from ai.security import AISecurityManager, PermissionLevel


_NOT_FOUND_RE = re.compile(r"not found|no such file|does not exist|no existe", re.IGNORECASE)
_FAILURE_RE = re.compile(
    r"❌|\berror\b|\bfailed\b|\bnot found\b|\bno such file\b|\btraceback\b",
    re.IGNORECASE,
)
_THINKING_OPEN = "<thinking>"
_THINKING_CLOSE = "</thinking>"


def strip_thinking(text: Any) -> str:
    cleaned = re.sub(r"<thinking>.*?</thinking>", "", str(text or ""), flags=re.DOTALL)
    cleaned = re.sub(r"<thinking>.*$", "", cleaned, flags=re.DOTALL)
    return cleaned.strip()


class ThinkingStream:
    def __init__(self, callback: Optional[Callable[[str, Optional[str]], None]]):
        self.callback = callback
        self.buffer = ""
        self.cursor = 0
        self.open = False

    def feed(self, delta: str) -> None:
        if not delta:
            return
        self.buffer += str(delta)
        while self._process():
            pass

    def flush(self) -> None:
        if not self.open:
            return
        tail = self.buffer[self.cursor:]
        if tail:
            self._emit(tail)
        self.cursor = len(self.buffer)
        self.open = False

    def _emit(self, text: str) -> None:
        if text and self.callback:
            self.callback("thinking_delta", text)

    def _process(self) -> bool:
        if not self.open:
            index = self.buffer.find(_THINKING_OPEN, self.cursor)
            if index == -1:
                tail = self.buffer[self.cursor:]
                keep = min(len(tail), len(_THINKING_OPEN) - 1)
                if len(tail) > keep:
                    self.cursor = len(self.buffer) - keep
                return False
            self.cursor = index + len(_THINKING_OPEN)
            self.open = True
            self._emit("\n")
            return True

        end = self.buffer.find(_THINKING_CLOSE, self.cursor)
        if end == -1:
            tail = self.buffer[self.cursor:]
            keep = min(len(tail), len(_THINKING_CLOSE) - 1)
            emit_length = len(tail) - keep
            if emit_length > 0:
                self._emit(tail[:emit_length])
                self.cursor += emit_length
            return False

        tail = self.buffer[self.cursor:end]
        if tail:
            self._emit(tail)
        self.cursor = end + len(_THINKING_CLOSE)
        self.open = False
        self._emit("\n")
        return True


@dataclass
class GoalTracker:
    """Estado interno del bucle hasta cumplir el objetivo."""

    goal: str
    max_steps: int = 10
    steps: int = 0
    failures: List[str] = field(default_factory=list)
    recent_failures: List[str] = field(default_factory=list)

    def begin_step(self) -> None:
        self.steps += 1

    def record_tool(self, name: str, result: Any) -> None:
        text = str(result)
        if _FAILURE_RE.search(text):
            detail = f"{name}: {text[:200]}"
            self.failures.append(detail)
            self.recent_failures.append(detail)
        else:
            self.recent_failures = []

    def clear_recent_failures(self) -> None:
        self.recent_failures = []

    @property
    def has_recent_failure(self) -> bool:
        return bool(self.recent_failures)


def _basename(path: Any) -> str:
    """Normalize a path to its basename for cross-form comparisons."""
    normalized = str(path).replace("\\", "/").rstrip("/")
    return os.path.basename(normalized)

def _apply_command(goal: str, workspace_root: str, callback=None) -> tuple[str, str]:
    """Expandir ``/comando`` y devolver (prompt, modelo opcional)."""
    resolution = resolve_command(goal, workspace_root or os.getcwd())
    if resolution is not None:
        if callback:
            callback("system", f"Comando aplicado: /{str(goal).strip().split()[0].lstrip('/')}")
        return resolution.prompt, resolution.model
    if str(goal).strip().startswith("/") and callback:
        names = ", ".join(list_commands(workspace_root or os.getcwd()))
        callback("system", f"Comando desconocido. Disponibles: {names or 'ninguno'}")
    return goal, ""


def _methodology_for_backend(workspace_root: str, goal: str, limit: int = 2):
    """Solo LiteLLM recibe el bundle SDD; OpenCode usa su propio catálogo."""
    backend = str(config.get("AI_BACKEND", "litellm") or "litellm").strip().lower()
    if is_opencode_backend(backend) or not config.get_bool("AI_SKILLS_AUTO", True):
        return "", []
    return build_methodology_context(workspace_root, goal, limit=limit)


class AIAgent:
    """Autonomous Agent capable of using tools to solve complex tasks."""

    def __init__(self):
        self.client = AIClient().backend_for("agent")
        self.tools = ToolRegistry()
        self.security = AISecurityManager(PermissionLevel.SAFE)
        self.max_steps = 10  # Prevent infinite loops
        self.history: List[Dict[str, Any]] = []
        self._unresolved_files: set = set()
        self.last_bug = None
        self.last_bug_explanation = None
        self._model_override = ""

    def start_task(
        self, 
        user_goal: str, 
        project_context: str = "", 
        workspace_root: str = "",
        callback: Optional[Callable[[str, Optional[str]], None]] = None,
        approval_callback: Optional[Callable[[str, Dict[str, Any]], bool]] = None
    ):
        """
        Start the agent loop for a given goal.
        
        Args:
            user_goal: The user's request.
            project_context: Context about the project (file tree, etc.)
            callback: Function to call with updates (status, final_answer).
                      callback("thinking", "Analyzing...")
                      callback("tool", "Executing: ls -la")
                      callback("answer", "Here is the result...")
            approval_callback: Function called when a tool needs user approval. Returns True if approved.
        """
        self.history = []
        # Bug #2: track files the agent failed to access so we never claim
        # success based on hallucinated content.
        self._unresolved_files: set = set()
        self.last_bug = None
        self.last_bug_explanation = None

        # Set tools CWD scope (Bug #5: keep in sync with the workspace/terminal)
        if not (workspace_root and self.tools.set_workspace_root(workspace_root)):
            self.tools.set_workspace_root(os.getcwd())

        if workspace_root:
            install_bundle(workspace_root)

        user_goal, command_model = _apply_command(
            user_goal, workspace_root or os.getcwd(), callback
        )
        self._model_override = command_model

        methodology_context, selected_skills = _methodology_for_backend(
            workspace_root or os.getcwd(), user_goal, limit=2
        )
        if selected_skills and callback:
            callback("system", "Skills aplicadas: " + ", ".join(item.name for item in selected_skills))

        plan_file = ensure_plan(
            workspace_root or os.getcwd(),
            user_goal,
            [item.name for item in selected_skills],
        )
        if callback:
            callback("plan", str(plan_file))

        # 1. System Prompt
        system_prompt = ai_prompts.get_agent_system_prompt(project_context, methodology_context)
        full_prompt = f"{system_prompt}\n\nUser Goal: {user_goal}"
        active_plan = plan_context(plan_file)
        if active_plan:
            full_prompt += f"\n\n{active_plan}\n\nActualiza .nano/agent_task.md tras cada acción."
        
        # 2. Add to history
        self.history.append({"role": "user", "content": full_prompt})
        
        tracker = GoalTracker(user_goal, self.max_steps)
        while tracker.steps < tracker.max_steps:
            tracker.begin_step()
            step_count = tracker.steps
            logger.info(f"🔄 Agent Step {step_count}/{self.max_steps}")
            
            try:
                if callback: callback("thinking", f"Step {step_count}: Reasoning...")
                thinking_stream = ThinkingStream(callback)
                llm_kwargs = {
                    "messages": self.history,
                    "tools": self.tools.get_tool_schemas(),
                }
                try:
                    parameters = inspect.signature(self._call_llm).parameters
                    if "on_delta" in parameters or any(
                        item.kind == inspect.Parameter.VAR_KEYWORD
                        for item in parameters.values()
                    ):
                        llm_kwargs["on_delta"] = thinking_stream.feed
                except (TypeError, ValueError):
                    pass
                response = self._call_llm(**llm_kwargs)
                thinking_stream.flush()

                if not response.choices:
                    logger.error("Empty response from LLM (no choices)")
                    if callback: callback("error", "The model returned an empty response. Retrying...")
                    continue

                message = response.choices[0].message
                content = strip_thinking(message.content)
                tool_calls = getattr(message, 'tool_calls', None)

                if content:
                    logger.info(f"🤖 Agent Thought: {content}")
                    self.history.append({"role": "assistant", "content": content})
                    if callback: callback("thought", content)
                
                if tool_calls:
                    tool_calls_list = []
                    for tc in tool_calls:
                        tool_calls_list.append({
                            "id": tc.id,
                            "type": "function",
                            "function": {
                                "name": tc.function.name,
                                "arguments": tc.function.arguments
                            }
                        })
                    assistant_msg = {"role": "assistant", "content": content or "", "tool_calls": tool_calls_list}
                    self.history.append(assistant_msg)
                    
                    for tc in tool_calls:
                        func_name = tc.function.name
                        func_args_str = tc.function.arguments
                        func_id = tc.id
                        
                        if callback: callback("tool", f"Executing {func_name}...")
                        
                        func_args: Dict[str, Any] = {}
                        try:
                            func_args = json.loads(func_args_str)

                            if self.security.requires_approval(func_name, func_args):
                                if approval_callback:
                                    if callback: callback("system", f"⚠️ Asking permission to run {func_name}...")
                                    approved = approval_callback(func_name, func_args)
                                else:
                                    approved = False
                                    logger.warning(f"Approval required for {func_name} but no callback provided.")
                            else:
                                approved = True
                                
                            if approved:
                                result = self.tools.execute_tool(func_name, func_args)
                            else:
                                result = "Error: Tool execution denied by user."
                        except Exception as e:
                            result = f"Error processing tool call: {e}"
                        
                        logger.info(f"🛠️ Tool Output ({func_name}): {result}")
                        tracker.record_tool(func_name, result)
                        append_activity(plan_file, f"{func_name}: {str(result)[:160]}")

                        if func_name in ("terminal_run", "command_status"):
                            bug = detect_terminal_bug(str(result))
                            if bug is not None:
                                self.last_bug = bug
                                self.last_bug_explanation = explain_bug(bug)
                                append_activity(
                                    plan_file,
                                    f"bug detectado ({bug.kind}): {bug.message}",
                                )
                                append_activity(
                                    plan_file,
                                    f"explicación: {self.last_bug_explanation.title}",
                                )
                                tracker.clear_recent_failures()
                                if callback:
                                    callback("bug", json.dumps(bug.to_dict(), ensure_ascii=False))
                                    callback("bug_explanation", self.last_bug_explanation.to_text())

                        if callback:
                            callback("plan_updated", str(plan_file))

                        self._track_file_access(func_name, func_args, result)

                        self.history.append({
                            "role": "tool",
                            "tool_call_id": func_id,
                            "name": func_name,
                            "content": str(result)
                        })
                    continue

                final_text = content or ""

                if self._unresolved_files:
                    msg = (
                        "No pude completar la tarea: los siguientes archivos no "
                        "existen o no se pudieron leer: "
                        + ", ".join(sorted(self._unresolved_files))
                        + ". Indica la ruta correcta o crea el archivo antes de continuar."
                    )
                    logger.warning(f"⚠️ {msg}")
                    if tracker.steps < tracker.max_steps:
                        self.history.append({"role": "user", "content": msg + " Corrige la ruta y continúa."})
                        if callback: callback("system", msg)
                        continue
                    if callback: callback("error", msg)
                    return msg

                if tracker.has_recent_failure:
                    corrective = (
                        "La última herramienta devolvió un error; corrígelo y continúa: "
                        + "; ".join(tracker.recent_failures)
                    )
                    logger.warning(f"⚠️ {corrective}")
                    self.history.append({"role": "user", "content": corrective})
                    if callback: callback("system", corrective)
                    continue

                if not final_text:
                    self.history.append({
                        "role": "user",
                        "content": "Continúa trabajando en el objetivo; aún no has devuelto una respuesta final.",
                    })
                    continue

                logger.info("✅ Agent finished (goal achieved).")
                mark_all_completed(plan_file)
                if callback:
                    callback("plan_updated", str(plan_file))
                    callback("answer", final_text)
                return final_text

            except StopIteration:
                logger.warning("LLM response stream ended before goal completion")
                break
            except Exception as e:
                logger.error(f"❌ Agent Loop Error: {e}")
                logger.error(traceback.format_exc())
                if callback: callback("error", str(e))
                return f"Error: {e}"
        
        if self._unresolved_files:
            return (
                "No pude completar la tarea: quedaron archivos sin resolver: "
                + ", ".join(sorted(self._unresolved_files))
            )
        if tracker.failures:
            return "Max steps reached con errores de herramientas pendientes."
        return "Max steps reached."

    def _track_file_access(self, func_name, func_args, result):
        """Record failed file accesses to prevent hallucinated success.

        Bug #2: si una tool falla porque el archivo no existe y el agente no
        lo crea/actualiza después, la tarea queda marcada como no resuelta.
        """
        if not isinstance(func_args, dict):
            return

        path = func_args.get("path")
        if not path:
            return

        name = _basename(path)
        if not name:
            return

        succeeded = not str(result).lstrip().startswith("❌")

        if succeeded:
            self._unresolved_files.discard(name)
        elif not succeeded and _NOT_FOUND_RE.search(str(result)):
            self._unresolved_files.add(name)
            logger.warning(f"Agent referenced missing/unreadable file: {name}")

    def _call_llm(self, messages, tools=None, on_delta=None):
        """Use AIClient for chat completions with visible thinking stream."""
        model = self._model_override or config.get('AI_MODEL', 'gemini/gemini-2.0-flash-exp')
        if config.get_bool("AI_COT_STREAM", True) and hasattr(self.client, "stream_chat_completion"):
            return self.client.stream_chat_completion(
                messages=messages,
                model=model,
                tools=tools,
                on_delta=on_delta,
            )
        return self.client.chat_completion(
            messages=messages,
            model=model,
            tools=tools
        )
