"""Per-run scratch state shared between the agent loop, the tools and the firewall hook.
One chat runs at a time per playground session (routes hold a lock), so keying by session id is safe."""
from __future__ import annotations

import threading


class TraceRegistry:
    def __init__(self):
        self._events: dict[str, list[dict]] = {}
        self._lock = threading.Lock()

    def start(self, sid: str) -> None:
        with self._lock:
            self._events[sid] = []

    def add(self, sid: str, event: dict) -> None:
        with self._lock:
            self._events.setdefault(sid, []).append(event)

    def pop(self, sid: str) -> list[dict]:
        with self._lock:
            return self._events.pop(sid, [])


class RunContextRegistry:
    def __init__(self):
        self._ctx: dict[str, dict] = {}
        self._lock = threading.Lock()

    def set(self, sid: str, firewall_on: bool, user_task: str) -> None:
        with self._lock:
            self._ctx[sid] = {"firewall_on": firewall_on, "user_task": user_task}

    def get(self, sid: str) -> dict:
        with self._lock:
            return dict(self._ctx.get(sid, {"firewall_on": True, "user_task": ""}))


TRACES = TraceRegistry()
RUN_CONTEXT = RunContextRegistry()
