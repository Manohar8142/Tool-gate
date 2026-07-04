"""Append-only JSONL audit log — one line per authorization decision.

Every decision (including allows) is recorded so a session can be fully
reconstructed after an incident. This is the compliance surface: EU AI Act
high-risk obligations require exactly this kind of action-level traceability.
"""

from __future__ import annotations

import json
import threading
from datetime import datetime, timezone
from pathlib import Path

from toolgate.models import Decision, ToolCall
from toolgate.session import Session


class AuditLog:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()

    def write(self, call: ToolCall, decision: Decision, session: Session) -> None:
        record = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "session": session.session_id,
            "agent": call.agent_id,
            "tool": call.tool,
            "args": call.args,
            "action": decision.action,
            "rule": decision.rule,
            "reason": decision.reason,
            "session_tainted": session.tainted,
        }
        line = json.dumps(record, ensure_ascii=False, default=str)
        with self._lock, open(self.path, "a", encoding="utf-8") as f:
            f.write(line + "\n")
