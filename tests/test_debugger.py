"""Unit tests for the debugger module."""
import pytest

from core.debugger.breakpoint_manager import BreakpointManager
from core.debugger.variable_inspector import Variable, VariableInspector
from core.debugger.call_stack import CallStack, StackFrame
from core.debugger.launch_config import LaunchConfigManager, LaunchConfiguration


@pytest.fixture
def bp_manager():
    """Fresh BreakpointManager instance."""
    return BreakpointManager()


def test_add_breakpoint(bp_manager):
    """Test adding a breakpoint."""
    assert bp_manager.add_breakpoint("test.py", 10) is True
    assert bp_manager.has_breakpoint("test.py", 10) is True


def test_add_duplicate_breakpoint(bp_manager):
    """Adding the same breakpoint twice should return False."""
    bp_manager.add_breakpoint("test.py", 5)
    assert bp_manager.add_breakpoint("test.py", 5) is False


def test_add_invalid_line(bp_manager):
    """Adding a breakpoint at line 0 or negative should fail."""
    assert bp_manager.add_breakpoint("test.py", 0) is False
    assert bp_manager.add_breakpoint("test.py", -1) is False


def test_remove_breakpoint(bp_manager):
    """Test removing an existing breakpoint."""
    bp_manager.add_breakpoint("test.py", 10)
    assert bp_manager.remove_breakpoint("test.py", 10) is True
    assert bp_manager.has_breakpoint("test.py", 10) is False


def test_remove_nonexistent(bp_manager):
    """Removing a breakpoint that doesn't exist should return False."""
    assert bp_manager.remove_breakpoint("test.py", 99) is False


def test_toggle_breakpoint(bp_manager):
    """Toggle should add if absent and remove if present."""
    # First toggle: add
    assert bp_manager.toggle_breakpoint("test.py", 7) is True
    assert bp_manager.has_breakpoint("test.py", 7) is True

    # Second toggle: remove
    assert bp_manager.toggle_breakpoint("test.py", 7) is False
    assert bp_manager.has_breakpoint("test.py", 7) is False


def test_get_breakpoints_sorted(bp_manager):
    """Breakpoints should be returned in sorted order."""
    bp_manager.add_breakpoint("test.py", 20)
    bp_manager.add_breakpoint("test.py", 5)
    bp_manager.add_breakpoint("test.py", 12)
    assert bp_manager.get_breakpoints("test.py") == [5, 12, 20]


def test_get_breakpoints_empty_file(bp_manager):
    """Getting breakpoints for a file with none should return empty list."""
    assert bp_manager.get_breakpoints("nonexistent.py") == []


def test_multiple_files(bp_manager):
    """Test breakpoints across multiple files."""
    bp_manager.add_breakpoint("a.py", 1)
    bp_manager.add_breakpoint("b.py", 2)
    bp_manager.add_breakpoint("a.py", 3)

    assert bp_manager.get_breakpoints("a.py") == [1, 3]
    assert bp_manager.get_breakpoints("b.py") == [2]


def test_clear_file(bp_manager):
    """Clearing breakpoints for one file shouldn't affect others."""
    bp_manager.add_breakpoint("a.py", 1)
    bp_manager.add_breakpoint("a.py", 5)
    bp_manager.add_breakpoint("b.py", 10)

    assert bp_manager.clear_file("a.py") == 2
    assert bp_manager.get_breakpoints("a.py") == []
    assert bp_manager.get_breakpoints("b.py") == [10]


def test_clear_all(bp_manager):
    """Clear all should remove everything."""
    bp_manager.add_breakpoint("a.py", 1)
    bp_manager.add_breakpoint("b.py", 2)

    assert bp_manager.clear_all() == 2
    assert bp_manager.get_all_breakpoints() == {}


def test_get_all_breakpoints(bp_manager):
    """Test aggregated breakpoint retrieval."""
    bp_manager.add_breakpoint("x.py", 10)
    bp_manager.add_breakpoint("y.py", 3)
    bp_manager.add_breakpoint("x.py", 2)

    result = bp_manager.get_all_breakpoints()
    assert result == {"x.py": [2, 10], "y.py": [3]}


def test_listener_called(bp_manager):
    """Test that listeners are notified on add/remove."""
    events = []
    bp_manager.add_listener(lambda fp, ln, added: events.append((fp, ln, added)))

    bp_manager.add_breakpoint("test.py", 5)
    bp_manager.remove_breakpoint("test.py", 5)

    assert events == [
        ("test.py", 5, True),
        ("test.py", 5, False),
    ]


# ── VariableInspector ───────────────────────────────────────────


class TestVariableInspector:
    @pytest.fixture
    def inspector(self):
        return VariableInspector()

    def test_parse_simple(self, inspector):
        vars_ = inspector.parse_variables("{'x': 1, 'y': 'a'}", "local")
        assert [(v.name, v.value, v.type_name) for v in vars_] == [
            ("x", "1", "int"),
            ("y", "'a'", "str"),
        ]

    def test_parse_nested_and_commas(self, inspector):
        vars_ = inspector.parse_variables(
            "{'items': [1, 2, 3], 'msg': 'hello, world', 'd': {'a': 1}}", "local"
        )
        by_name = {v.name: v for v in vars_}
        assert by_name["items"].value == "[1, 2, 3]"
        assert by_name["items"].type_name == "list"
        assert by_name["msg"].value == "'hello, world'"
        assert by_name["d"].type_name == "dict"

    def test_parse_empty_or_invalid(self, inspector):
        assert inspector.parse_variables("") == []
        assert inspector.parse_variables("no dict here") == []

    def test_type_inference(self):
        assert VariableInspector.parse_variables("{'a': True}")[0].type_name == "bool"
        assert VariableInspector.parse_variables("{'a': None}")[0].type_name == "NoneType"
        assert VariableInspector.parse_variables("{'a': 1.5}")[0].type_name == "float"
        assert VariableInspector.parse_variables("{'a': (1,)}")[0].type_name == "tuple"

    def test_is_expandable(self):
        assert Variable("x", "[1, 2]").is_expandable is True
        assert Variable("x", "1").is_expandable is False

    def test_parse_and_set_and_listener(self, inspector):
        events = []
        inspector.add_listener(lambda scope: events.append(scope))
        inspector.parse_and_set("{'x': 1}", "local")
        assert events == ["local"]
        assert inspector.find("x").value == "1"

    def test_get_and_clear_scopes(self, inspector):
        inspector.set_variables([Variable("g", "1", "global")], "global")
        assert inspector.get_variables("global")[0].name == "g"
        assert len(inspector.get_variables()) == 1
        inspector.clear()
        assert inspector.get_variables() == []

    def test_invalid_scope_raises(self, inspector):
        with pytest.raises(ValueError):
            inspector.set_variables([], "bogus")

    def test_to_dict(self):
        assert Variable("x", "1", "local", "int").to_dict()["name"] == "x"


# ── CallStack ───────────────────────────────────────────────────


class TestCallStack:
    def test_parse_where(self):
        output = (
            "> /tmp/a.py(15)inner()\n"
            "-> print(x)\n"
            "  /tmp/a.py(20)outer()\n"
            "-> inner()\n"
        )
        frames = CallStack.parse_where(output)
        assert [(f.line, f.function, f.is_current) for f in frames] == [
            (15, "inner", True),
            (20, "outer", False),
        ]
        assert frames[0].file_path == "/tmp/a.py"

    def test_parse_empty(self):
        assert CallStack.parse_where("") == []

    def test_parse_traceback_format(self):
        """También se parsea el formato de traceback estándar."""
        output = (
            '  File "/tmp/a.py", line 15, in inner\n'
            '  File "/tmp/b.py", line 20, in outer\n'
        )
        frames = CallStack.parse_where(output)
        assert [(f.file_path, f.line, f.function) for f in frames] == [
            ("/tmp/a.py", 15, "inner"),
            ("/tmp/b.py", 20, "outer"),
        ]

    def test_current_frame(self):
        stack = CallStack()
        stack.set_frames(CallStack.parse_where("> /a.py(1)m()\n  /b.py(2)n()"))
        assert stack.current_frame().function == "m"

    def test_listener_and_clear(self):
        stack = CallStack()
        events = []
        stack.add_listener(lambda frames: events.append(len(frames)))
        stack.set_frames([StackFrame(0, "a.py", 1, "m")])
        stack.clear()
        assert events == [1, 0]

    def test_frame_at(self):
        stack = CallStack()
        stack.set_frames([StackFrame(0, "a.py", 1, "m"), StackFrame(1, "b.py", 2, "n")])
        assert stack.frame_at(1).function == "n"
        assert stack.frame_at(99) is None

    def test_to_dict(self):
        assert StackFrame(0, "/a.py", 1, "m").to_dict()["line"] == 1


# ── LaunchConfigManager ─────────────────────────────────────────


class TestLaunchConfig:
    def test_default_data_parses(self):
        cfgs = LaunchConfigManager.parse(LaunchConfigManager.default_data())
        assert len(cfg) == 1 if False else len(cfgs) == 1
        assert cfgs[0].type == "python"

    def test_parse_skips_invalid(self):
        data = {
            "version": "0.2.0",
            "configurations": [
                {"name": "ok", "type": "python", "request": "launch"},
                {"type": "python"},  # missing name
                {"name": "badtype", "type": "ruby"},
            ],
        }
        configs = LaunchConfigManager.parse(data)
        assert [c.name for c in configs] == ["ok"]

    def test_validate(self):
        assert LaunchConfigManager.validate({"name": "a", "type": "python"}) is True
        assert LaunchConfigManager.validate({"type": "python"}) is False
        assert LaunchConfigManager.validate({"name": "a", "type": "nope"}) is False
        assert LaunchConfigManager.validate({"name": "a", "args": "oops"}) is False
        assert LaunchConfigManager.validate("nope") is False

    def test_get_by_name(self):
        mgr = LaunchConfigManager()
        mgr.set_configurations(LaunchConfigManager.parse(LaunchConfigManager.default_data()))
        assert mgr.get_by_name("Python: Current File").request == "launch"
        assert mgr.get_by_name("missing") is None

    def test_load_missing_uses_default(self, tmp_path):
        mgr = LaunchConfigManager()
        configs = mgr.load(str(tmp_path / "nope.json"))
        assert configs and configs[0].type == "python"

    def test_save_and_load_roundtrip(self, tmp_path):
        path = tmp_path / ".nano" / "launch.json"
        mgr = LaunchConfigManager()
        mgr.set_configurations([
            LaunchConfiguration(name="Custom", program="main.py", args=["--x"])
        ])
        assert mgr.save(str(path)) is True

        reloaded = LaunchConfigManager()
        configs = reloaded.load(str(path))
        assert configs[0].name == "Custom"
        assert configs[0].args == ["--x"]

    def test_load_invalid_json_uses_default(self, tmp_path):
        path = tmp_path / "launch.json"
        path.write_text("{ not valid json")
        mgr = LaunchConfigManager()
        configs = mgr.load(str(path))
        assert configs and configs[0].name == "Python: Current File"


# ── ExecutionController (no subprocess) ─────────────────────────


class TestExecutionController:
    def test_requests_noop_when_not_running(self):
        from core.debugger.execution_controller import ExecutionController

        controller = ExecutionController()
        assert controller.is_running is False
        # Should not raise even though no process is running.
        controller.request_variables()
        controller.request_call_stack()
        controller.send_command("n")
        controller.stop()

    def test_import_via_package(self):
        from core.debugger import (
            VariableInspector as VI,
            CallStack as CS,
            LaunchConfigManager as LCM,
        )
        assert VI and CS and LCM
