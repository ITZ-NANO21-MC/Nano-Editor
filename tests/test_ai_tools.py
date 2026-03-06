import os
import pytest
import tempfile
from ai.tools import ToolRegistry

@pytest.fixture
def tools():
    return ToolRegistry()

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

def test_terminal_run_async(tools):
    # Run a simple echo command
    res = tools.terminal_run("echo 'hello async world'")
    assert "✅" in res
    assert "ID:" in res
    
    # Extract ID
    cmd_id = res.split("ID: ")[1].split("\n")[0].strip()
    assert len(cmd_id) == 8
    
    # Check status
    import time
    time.sleep(0.2) # Let it finish
    status_res = tools.command_status(cmd_id)
    assert "Status: DONE" in status_res
    assert "hello async world" in status_res

def test_send_command_input(tools):
    # Run a python script that waits for input
    script = 'import sys; name = input(); print(f"Hello {name}")'
    res = tools.terminal_run(f'python3 -c \'{script}\'')
    
    cmd_id = res.split("ID: ")[1].split("\n")[0].strip()
    
    import time
    time.sleep(0.5) 
    # process should be RUNNING and waiting
    status1 = tools.command_status(cmd_id)
    assert "Status: RUNNING" in status1
    
    # Send input
    input_res = tools.send_command_input(cmd_id, "Nano\n")
    assert "✅ Input sent" in input_res
    
    time.sleep(0.5)
    # process should be DONE now
    status2 = tools.command_status(cmd_id)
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
