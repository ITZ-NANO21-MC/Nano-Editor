"""Colas locales de serialización por sesión ACP."""
from __future__ import annotations

import threading
from collections import deque
from concurrent.futures import Future
from typing import Callable, Dict, Optional


class SessionQueue:
    def __init__(self, session_id: str) -> None:
        self.session_id = str(session_id)
        self._tasks = deque()
        self._lock = threading.Lock()
        self._running = False

    @property
    def pending(self) -> int:
        with self._lock:
            return len(self._tasks)

    def submit(self, func: Callable, *args, **kwargs) -> Future:
        future: Future = Future()
        with self._lock:
            self._tasks.append((future, func, args, kwargs))
            if self._running:
                return future
            self._running = True
        threading.Thread(target=self._drain, daemon=True).start()
        return future

    def _drain(self) -> None:
        while True:
            with self._lock:
                if not self._tasks:
                    self._running = False
                    return
                future, func, args, kwargs = self._tasks.popleft()
            if not future.set_running_or_notify_cancel():
                continue
            try:
                future.set_result(func(*args, **kwargs))
            except BaseException as error:
                future.set_exception(error)


class SessionQueueRegistry:
    def __init__(self) -> None:
        self._queues: Dict[str, SessionQueue] = {}
        self._lock = threading.Lock()

    def get(self, session_id: str) -> SessionQueue:
        key = str(session_id)
        with self._lock:
            queue = self._queues.get(key)
            if queue is None:
                queue = SessionQueue(key)
                self._queues[key] = queue
            return queue

    def remove(self, session_id: str) -> None:
        with self._lock:
            self._queues.pop(str(session_id), None)

    def get_if_exists(self, session_id: str) -> Optional[SessionQueue]:
        with self._lock:
            return self._queues.get(str(session_id))


session_queues = SessionQueueRegistry()
