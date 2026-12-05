import os
import pytest
import tempfile
from ai.tools import ToolRegistry

@pytest.fixture
def tools():
    registry = ToolRegistry()
    yield registry
    registry.dispose()

@pytest.fixture
def temp_workspace():
    with tempfile.TemporaryDirectory() as d:
        # Create some files
        with open(os.path.join(d, "file1.txt"), "w") as f:
            f.write("Hello World\nLine 2 is here\nfoo bar baz")
            
        with open(os.path.join(d, "file2.py"), "w") as f:
            f.write("def foo():\n    return 42\n")
            
        os.mkdir(os.path.join(d, "subdir"))
        with open(os.path.join(d, "subdir", "nested.txt"), "w") as f:
            f.write("nested level content with foo inside")
            
        yield d

def test_list_dir(tools, temp_workspace):
    res = tools.list_dir(temp_workspace)
    assert "file1.txt" in res
    assert "subdir" in res
    assert "<DIR>" in res
    assert "<FILE>" in res

def test_list_dir_not_found(tools):
    res = tools.list_dir("/non/existent/path/123999")
    assert "Error: Directory not found" in res

def test_grep_search(tools, temp_workspace):
    res = tools.grep_search(temp_workspace, "foo")
    # should find in file1.txt, file2.py, and nested.txt
    assert "file1.txt:3:foo bar baz" in res
    assert "file2.py:1:def foo():" in res
    assert "subdir/nested.txt:1:nested level content with foo inside" in res.replace('\\', '/')

def test_grep_search_regex(tools, temp_workspace):
    res = tools.grep_search(temp_workspace, "^def ")
    assert "file2.py:1:def foo():" in res
    assert "file1.txt" not in res

def test_grep_search_non_utf8_file(tools, temp_workspace):
    """Bug #4: non-UTF8 files must not abort or silently hide matches."""
    path = os.path.join(temp_workspace, "latin.txt")
    with open(path, "wb") as f:
        f.write("caf\xe9 target_word aqui\n".encode("latin-1"))

    res = tools.grep_search(temp_workspace, "target_word")
    assert "latin.txt:1:" in res
    assert "target_word" in res


def test_grep_search_skips_binary(tools, temp_workspace):
    """Binary files (NUL bytes) are skipped cleanly."""
    path = os.path.join(temp_workspace, "blob.bin")
    with open(path, "wb") as f:
        f.write(b"\x00\x01\x02target_word\x00")

    res = tools.grep_search(temp_workspace, "target_word")
    assert "blob.bin" not in res
    assert "❌" not in res


def test_grep_search_reports_unreadable(tools, temp_workspace):
    """Bug #4: unreadable files are reported instead of being silently ignored."""
    link = os.path.join(temp_workspace, "broken_link")
    os.symlink(os.path.join(temp_workspace, "does_not_exist"), link)

    res = tools.grep_search(temp_workspace, "Hello")
    assert "file1.txt:1:" in res
    assert "could not be read" in res


def test_replace_file_content(tools, temp_workspace):
    target_file = os.path.join(temp_workspace, "file2.py")
    
    # Successful replacement
    res = tools.replace_file_content(
        target_file, 
        target_text="    return 42\n", 
        replacement_text="    return 99\n"
    )
    assert "✅" in res
    
    with open(target_file, "r") as f:
        content = f.read()
    assert "return 99" in content
    assert "return 42" not in content

def test_replace_file_content_not_found(tools, temp_workspace):
    target_file = os.path.join(temp_workspace, "file1.txt")
    
    # Missing text
    res = tools.replace_file_content(target_file, "Line 3", "Line 4")
    assert "❌ Error" in res
    
    # Duplicate text (fails safe)
    with open(target_file, "a") as f:
        f.write("\nfoo")
    res = tools.replace_file_content(target_file, "foo", "bar") # "foo" appears twice now
    assert "❌ Error" in res
    assert "multiple times" in res

def test_replace_file_content_tolerates_indentation(tools, temp_workspace):
    """Bug #6: match a block even when the AI got whitespace/tabs wrong."""
    path = os.path.join(temp_workspace, "indent.py")
    replacement = "def foo():\n    if x:\n        return 2\n"
    with open(path, "w") as f:
        f.write("def foo():\n    if x:\n        return 1\n")

    target_with_tabs = "def foo():\n\tif x:\n\t\treturn 1\n"
    res = tools.replace_file_content(path, target_with_tabs, replacement)

    assert "✅" in res
    with open(path) as f:
        content = f.read()
    assert content == replacement


def test_replace_file_content_reindents_unindented_target(tools, temp_workspace):
    """Bug #6: an unindented snippet adopts the file's indentation."""
    path = os.path.join(temp_workspace, "nested.py")
    with open(path, "w") as f:
        f.write("if True:\n    value = 1\n    other = 2\n")

    res = tools.replace_file_content(path, "value = 1", "value = 3")
    assert "✅" in res

    with open(path) as f:
        content = f.read()
    assert "    value = 3\n" in content
    assert "    other = 2\n" in content


def test_replace_file_content_still_fails_when_absent(tools, temp_workspace):
    """Bug #6: tolerant matching must not invent matches."""
    path = os.path.join(temp_workspace, "absent.py")
    with open(path, "w") as f:
        f.write("a = 1\n")

    res = tools.replace_file_content(path, "totally = missing", "x = 2")
    assert "❌ Error" in res
    with open(path) as f:
        assert f.read() == "a = 1\n"


def _wait_for_status(tools, cmd_id, expected, timeout=15.0):
    """Espera activa a que el comando alcance el estado esperado."""
    import time
    deadline = time.time() + timeout
    status = ""
    while time.time() < deadline:
        status = tools.command_status(cmd_id)
        if expected in status:
            return status
        time.sleep(0.05)
    return status


def test_terminal_run_async(tools):
    # Run a simple echo command
    res = tools.terminal_run("echo 'hello async world'")
    assert "✅" in res
    assert "ID:" in res
    
    # Extract ID
    cmd_id = res.split("ID: ")[1].split("\n")[0].strip()
    assert len(cmd_id) == 8
    
    # Check status
    status_res = _wait_for_status(tools, cmd_id, "Status: DONE")
    assert "Status: DONE" in status_res
    assert "hello async world" in status_res

def test_send_command_input(tools):
    # Run a python script that waits for input
    script = 'import sys; name = input(); print(f"Hello {name}")'
    res = tools.terminal_run(f'python3 -c \'{script}\'')
    
    cmd_id = res.split("ID: ")[1].split("\n")[0].strip()
    
    # process should be RUNNING and waiting
    status1 = _wait_for_status(tools, cmd_id, "Status: RUNNING")
    assert "Status: RUNNING" in status1
    
    # Send input
    input_res = tools.send_command_input(cmd_id, "Nano\n")
    assert "✅ Input sent" in input_res
    
    # process should be DONE now
    status2 = _wait_for_status(tools, cmd_id, "Status: DONE")
    assert "Status: DONE" in status2
    assert "Hello Nano" in status2

def test_find_by_name(tools):
    import os
    # Create some dummy files in CWD specifically for finding
    dummy_dir = "test_find_dummy_dir"
    os.makedirs(dummy_dir, exist_ok=True)
    with open(os.path.join(dummy_dir, "nano_awesome_script.py"), "w") as f:
        f.write("# dummy")
    with open(os.path.join(dummy_dir, "nano_awesome_ui.py"), "w") as f:
        f.write("# dummy")
    with open(os.path.join(dummy_dir, ".hidden_script.sh"), "w") as f:
        f.write("# dummy")
        
    try:
        # Test standard pattern
        res1 = tools.find_by_name("nano_awesome_*.py")
        assert "nano_awesome_script.py" in res1
        assert "nano_awesome_ui.py" in res1
        
        # Test no matches
        res2 = tools.find_by_name("nonexistent_pattern_12345.xyz")
        assert "No files found matching pattern" in res2
        
    finally:
        # Cleanup
        os.remove(os.path.join(dummy_dir, "nano_awesome_script.py"))
        os.remove(os.path.join(dummy_dir, "nano_awesome_ui.py"))
        os.remove(os.path.join(dummy_dir, ".hidden_script.sh"))
        os.rmdir(dummy_dir)

def test_workspace_root_follows_terminal_cwd(tools, temp_workspace):
    """Bug #5: ToolRegistry follows the terminal's working directory."""
    from event_bus import event_bus, Events
    event_bus.emit(Events.CWD_CHANGED, temp_workspace)
    assert tools.workspace_root == os.path.abspath(temp_workspace)
    assert tools._resolve_path("file1.txt") == os.path.join(
        os.path.abspath(temp_workspace), "file1.txt"
    )


def test_workspace_root_follows_workspace_changed(tools, temp_workspace):
    """Bug #5: ToolRegistry adopts the first workspace folder."""
    from event_bus import event_bus, Events
    event_bus.emit(Events.WORKSPACE_CHANGED, [temp_workspace])
    assert tools.workspace_root == os.path.abspath(temp_workspace)


def test_update_task_plan(tools):
    import os
    res1 = tools.update_task_plan(
        title="Test Project",
        description="A dummy test for planning",
        steps=[
            {"id": "1", "title": "Setup", "status": "completed"},
            {"id": "2", "title": "Implement", "status": "in_progress"},
            {"id": "3", "title": "Testing", "status": "pending"}
        ]
    )
    assert "Successfully updated task plan at" in res1
    
    task_file_path = os.path.join(tools.workspace_root, ".nano", "agent_task.md")
    assert os.path.exists(task_file_path)
    
    with open(task_file_path, "r", encoding="utf-8") as f:
        content = f.read()
        assert "Test Project" in content
        assert "A dummy test for planning" in content
        assert "[x] **Step 1**: Setup (completed)" in content
        assert "[-] **Step 2**: Implement (in_progress)" in content
        assert "[ ] **Step 3**: Testing (pending)" in content
        
    os.remove(task_file_path)


def test_notify_user_emits_non_blocking_event(tools):
    from event_bus import Events, event_bus

    received = []

    def listener(payload):
        received.append(payload)

    event_bus.subscribe(Events.USER_NOTIFICATION, listener)
    try:
        result = tools.notify_user("Procesando archivos", "warning")
        assert "Notification (warning)" in result
        assert received == [{"message": "Procesando archivos", "type": "warning"}]
    finally:
        event_bus.unsubscribe(Events.USER_NOTIFICATION, listener)


def test_notify_user_validates_type_and_message(tools):
    assert "Notification (info)" in tools.notify_user("Aviso", "bogus")
    assert "Error" in tools.notify_user("   ")


def test_notify_user_is_registered(tools):
    names = [schema["function"]["name"] for schema in tools.get_tool_schemas()]
    assert names.count("notify_user") == 1
