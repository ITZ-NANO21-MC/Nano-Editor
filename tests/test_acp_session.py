"""Tests de serialización por sesión ACP (T-054)."""
import json
import threading
import time
from collections import deque

from ai.acp_session import SessionQueueRegistry
from ai.opencode_backend import OpenCodeBackend


class _Stdout:
    def __init__(self):
        self.lines = deque()

    def push(self, payload):
        self.lines.append(json.dumps(payload, ensure_ascii=False) + "\n")

    def readline(self):
        return self.lines.popleft() if self.lines else ""


class _Stdin:
    def __init__(self, owner):
        self.owner = owner

    def write(self, line):
        self.owner.on_write(json.loads(line))

    def flush(self):
        pass


class FakeProcess:
    def __init__(self):
        self.stdin = _Stdin(self)
        self.stdout = _Stdout()
        self.stderr = iter(())
        self.requests = []

    def on_write(self, message):
        if "method" not in message:
            return
        self.requests.append(message)
        request_id = message.get("id")
        if message["method"] == "initialize":
            self.stdout.push(
                {"jsonrpc": "2.0", "id": request_id, "result": {"protocolVersion": 1, "agentCapabilities": {}}}
            )
        elif message["method"] == "session/new":
            self.stdout.push({"jsonrpc": "2.0", "id": request_id, "result": {"sessionId": "ses_1"}})
        elif message["method"] == "session/prompt":
            self.stdout.push({"jsonrpc": "2.0", "id": request_id, "result": {"stopReason": "end_turn"}})

    def poll(self):
        return None

    def terminate(self):
        pass

    def wait(self, timeout=None):
        return 0

    def kill(self):
        pass


def test_same_session_tasks_are_serialized():
    queue = SessionQueueRegistry().get("ses_1")
    order = []

    def task(name):
        order.append(f"{name}:start")
        time.sleep(0.02)
        order.append(f"{name}:end")
        return name

    futures = [queue.submit(task, name) for name in ("a", "b", "c")]
    assert [future.result(timeout=2) for future in futures] == ["a", "b", "c"]
    assert order == [
        "a:start", "a:end",
        "b:start", "b:end",
        "c:start", "c:end",
    ]


def test_different_sessions_do_not_share_queue():
    registry = SessionQueueRegistry()
    assert registry.get("a") is not registry.get("b")

    started = []
    release = threading.Event()

    def task(name):
        started.append(name)
        release.wait(timeout=2)
        return name

    first = registry.get("a").submit(task, "a")
    second = registry.get("b").submit(task, "b")
    deadline = time.time() + 2
    while len(started) < 2 and time.time() < deadline:
        time.sleep(0.01)
    release.set()

    assert started == ["a", "b"]
    assert first.result(timeout=2) == "a"
    assert second.result(timeout=2) == "b"


def test_failed_task_does_not_block_queue():
    queue = SessionQueueRegistry().get("ses_1")

    def broken():
        raise RuntimeError("boom")

    failed = queue.submit(broken)
    ok = queue.submit(lambda: "ok")
    try:
        failed.result(timeout=2)
    except RuntimeError as error:
        assert str(error) == "boom"
    else:
        raise AssertionError("la tarea debía fallar")
    assert ok.result(timeout=2) == "ok"


def test_backend_uses_per_session_queue(tmp_path):
    process = FakeProcess()
    registry = SessionQueueRegistry()
    backend = OpenCodeBackend(
        workspace_root=str(tmp_path),
        popen_factory=lambda *args, **options: process,
        queue_registry=registry,
    )
    results = []

    def run(text):
        results.append(backend.generate_content(text, "test/model"))

    threads = [threading.Thread(target=run, args=(f"hola-{index}",)) for index in range(3)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=5)

    prompts = [
        item["params"]["prompt"][0]["text"]
        for item in process.requests
        if item["method"] == "session/prompt"
    ]
    assert len(results) == 3
    assert sorted(prompts) == ["hola-0", "hola-1", "hola-2"]
    assert registry.get_if_exists("ses_1") is not None
    backend.close()
    assert registry.get_if_exists("ses_1") is None
