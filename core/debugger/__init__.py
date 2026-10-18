"""Debugger module for NanoEditor."""
from core.debugger.breakpoint_manager import BreakpointManager
from core.debugger.execution_controller import ExecutionController
from core.debugger.variable_inspector import Variable, VariableInspector
from core.debugger.call_stack import CallStack, StackFrame
from core.debugger.launch_config import LaunchConfigManager, LaunchConfiguration

__all__ = [
    "BreakpointManager",
    "ExecutionController",
    "Variable",
    "VariableInspector",
    "CallStack",
    "StackFrame",
    "LaunchConfigManager",
    "LaunchConfiguration",
]
