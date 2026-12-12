"""Simple event bus for decoupling components."""
from typing import Callable, Dict, List, Any, Optional

class EventBus:
    """Lightweight event bus using Observer pattern."""
    
    def __init__(self) -> None:
        self._listeners: Dict[str, List[Callable]] = {}
    
    def subscribe(self, event: str, callback: Callable[[Any], None]) -> None:
        """Subscribe to an event."""
        if event not in self._listeners:
            self._listeners[event] = []
        self._listeners[event].append(callback)
    
    def emit(self, event: str, data: Optional[Any] = None) -> None:
        """Emit an event to all subscribers."""
        if event in self._listeners:
            for callback in self._listeners[event]:
                try:
                    callback(data)
                except Exception as e:
                    from logger import logger
                    logger.error(f"Event callback error: {e}")
    
    def unsubscribe(self, event: str, callback: Callable) -> None:
        """Unsubscribe from an event."""
        if event in self._listeners and callback in self._listeners[event]:
            self._listeners[event].remove(callback)

class Events:
    """Event name constants."""
    # File events
    FILE_OPENED = "file_opened"
    FILE_SAVED = "file_saved"
    FILE_CLOSED = "file_closed"
    
    # Tab events
    TAB_CHANGED = "tab_changed"
    TAB_CREATED = "tab_created"
    TAB_CLOSED = "tab_closed"
    
    # Theme events
    THEME_CHANGED = "theme_changed"
    
    # AI events
    AI_STARTED = "ai_started"
    AI_COMPLETED = "ai_completed"
    AI_ERROR = "ai_error"
    USER_NOTIFICATION = "user_notification"
    BUG_DETECTED = "bug_detected"
    BUG_EXPLAINED = "bug_explained"
    SNIPPET_CREATED = "snippet_created"
    ARTIFACT_READY = "artifact_ready"
    CODE_REVIEWED = "code_reviewed"
    OPENCODE_UPDATE = "opencode_update"
    OPENCODE_PERMISSION_RESOLVED = "opencode_permission_resolved"
    AI_BACKEND_CHANGED = "ai_backend_changed"
    OPENCODE_CATALOG_RELOADED = "opencode_catalog_reloaded"
    OPENCODE_COMMANDS_UPDATED = "opencode_commands_updated"
    OPENCODE_SKILLS_AUTO = "opencode_skills_auto"
    MODEL_CATALOG_UPDATED = "model_catalog_updated"

    # File Tree Events
    FILE_OPEN_REQUEST = "file_open_request"
    FILE_RENAMED = "file_renamed"
    FILE_DELETED = "file_deleted"
    FOLDER_OPENED = "folder_opened"
    WORKSPACE_CHANGED = "workspace_changed"

    # Terminal events
    CWD_CHANGED = "cwd_changed"

    # Plugin events
    PLUGIN_LOADED = "plugin_loaded"
    MCP_TOOL_REQUEST = "mcp_tool_request"
    PLUGIN_UNLOADED = "plugin_unloaded"
    PLUGIN_ENABLED = "plugin_enabled"
    PLUGIN_DISABLED = "plugin_disabled"
    PLUGIN_RELOADED = "plugin_reloaded"
    PLUGINS_RELOADED = "plugins_reloaded"

# Global event bus instance
event_bus = EventBus()
