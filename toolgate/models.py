"""Core data types."""

from __future__ import annotations

import time
from dataclasses import dataclass, field

ALLOW = "allow"
DENY = "deny"
REQUIRE_APPROVAL = "require_approval"

VALID_ACTIONS = {ALLOW, DENY, REQUIRE_APPROVAL}


@dataclass
class ToolCall:
    """A single tool invocation an agent is attempting."""

    tool: str
    args: dict = field(default_factory=dict)
    agent_id: str = "default"
    timestamp: float = field(default_factory=time.time)


@dataclass
class Decision:
    """The engine's verdict on a tool call."""

    action: str
    rule: str | None = None
    reason: str = ""

    @property
    def allowed(self) -> bool:
        return self.action == ALLOW
