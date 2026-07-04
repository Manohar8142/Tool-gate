"""Session context — the accumulated state that makes decisions trajectory-aware.

Static RBAC answers "may this agent ever call this tool?". Session context
answers "should THIS call execute given everything that happened before it?" —
call volume, ordering, and whether untrusted data has entered the context.
"""

from __future__ import annotations

import time
from fnmatch import fnmatch

from toolgate.models import ToolCall


class Session:
    def __init__(self, session_id: str = "default", window_seconds: float = 300.0):
        self.session_id = session_id
        self.window_seconds = window_seconds
        self.history: list[ToolCall] = []
        self.tainted = False
        self.taint_source: str | None = None

    def record(self, call: ToolCall) -> None:
        self.history.append(call)

    def mark_tainted(self, source: str) -> None:
        # Taint is sticky for the life of the session: once untrusted content
        # is in the model's context there is no reliable way to un-see it.
        self.tainted = True
        if self.taint_source is None:
            self.taint_source = source

    def count_calls(
        self,
        pattern: str = "*",
        window_seconds: float | None = None,
        now: float | None = None,
    ) -> int:
        window = self.window_seconds if window_seconds is None else window_seconds
        now = time.time() if now is None else now
        return sum(
            1
            for c in self.history
            if fnmatch(c.tool, pattern) and (now - c.timestamp) <= window
        )

    def has_called(self, pattern: str) -> bool:
        return any(fnmatch(c.tool, pattern) for c in self.history)

    def recent_tools(self, n: int) -> list[str]:
        return [c.tool for c in self.history[-n:]]

    def to_dict(self) -> dict:
        return {
            "session_id": self.session_id,
            "window_seconds": self.window_seconds,
            "tainted": self.tainted,
            "taint_source": self.taint_source,
            "history": [
                {
                    "tool": c.tool,
                    "args": c.args,
                    "agent_id": c.agent_id,
                    "timestamp": c.timestamp,
                }
                for c in self.history
            ],
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Session":
        session = cls(
            session_id=data.get("session_id", "default"),
            window_seconds=data.get("window_seconds", 300.0),
        )
        session.tainted = data.get("tainted", False)
        session.taint_source = data.get("taint_source")
        session.history = [ToolCall(**c) for c in data.get("history", [])]
        return session
