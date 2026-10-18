"""Tests for the agent anti-hallucination guard (bug #2)."""
import json
from types import SimpleNamespace

from ai.agent import AIAgent, _basename


def _fake_response(content=None, tool_calls=None):
    return SimpleNamespace(
        choices=[SimpleNamespace(
            message=SimpleNamespace(content=content, tool_calls=tool_calls)
        )]
    )


def _make_tool_call(cid, name, args):
    return SimpleNamespace(
        id=cid,
        function=SimpleNamespace(name=name, arguments=json.dumps(args)),
    )


class TestBasename:
    def test_posix(self):
        assert _basename("/a/b/c.py") == "c.py"

    def test_windows(self):
        assert _basename("a\\b\\c.py") == "c.py"

    def test_trailing_slash(self):
        assert _basename("dir/") == "dir"


class TestTrackFileAccess:
    def test_records_missing_file(self):
        agent = AIAgent()
        agent._track_file_access(
            "fs_read_file", {"path": "/x/missing.py"},
            "❌ Error: File not found: /x/missing.py",
        )
        assert "missing.py" in agent._unresolved_files

    def test_write_resolves_file(self):
        agent = AIAgent()
        agent._unresolved_files.add("missing.py")
        agent._track_file_access(
            "fs_write_file", {"path": "/x/missing.py"}, "✅ File written successfully."
        )
        assert "missing.py" not in agent._unresolved_files

    def test_successful_read_does_not_flag(self):
        agent = AIAgent()
        agent._track_file_access("fs_read_file", {"path": "/x/ok.py"}, "print(1)")
        assert agent._unresolved_files == set()

    def test_non_path_tool_ignored(self):
        agent = AIAgent()
        agent._track_file_access("list_dir", {"path": None}, "❌ Error: Directory not found")
        assert agent._unresolved_files == set()


class TestFinalAnswerGuard:
    def test_aborts_on_missing_file(self, monkeypatch, tmp_path):
        agent = AIAgent()
        missing = str(tmp_path / "nope.py")

        responses = iter([
            _fake_response(
                content=None,
                tool_calls=[_make_tool_call("1", "fs_read_file", {"path": missing})],
            ),
            _fake_response(content="Done! I refactored nope.py", tool_calls=None),
        ])
        monkeypatch.setattr(agent, "_call_llm", lambda messages, tools=None: next(responses))

        result = agent.start_task("Revisa y refactoriza nope.py", workspace_root=str(tmp_path))

        assert "No pude completar la tarea" in result
        assert "nope.py" in result
        assert "Done!" not in result

    def test_normal_answer_passes(self, monkeypatch, tmp_path):
        agent = AIAgent()
        responses = iter([_fake_response(content="The answer is 42.", tool_calls=None)])
        monkeypatch.setattr(agent, "_call_llm", lambda messages, tools=None: next(responses))

        result = agent.start_task("What is the answer?", workspace_root=str(tmp_path))
        assert result == "The answer is 42."
