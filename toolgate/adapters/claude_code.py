"""Claude Code PreToolUse hook adapter.

Claude Code invokes the hook command once per tool call, passing JSON on
stdin. Each invocation is a fresh process, so session state (history, taint)
is persisted to disk keyed by Claude Code's session_id.

Decision mapping: allow -> "allow", deny -> "deny",
require_approval -> "ask" (Claude Code prompts the human).
"""

from __future__ import annotations

import json
from pathlib import Path

from toolgate.engine import Engine
from toolgate.models import ALLOW, DENY, ToolCall
from toolgate.policy import Policy
from toolgate.session import Session

_DECISION_MAP = {ALLOW: "allow", DENY: "deny", "require_approval": "ask"}


def _session_path(state_dir: Path, session_id: str) -> Path:
    safe = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in session_id)
    return state_dir / f"{safe}.json"


def load_session(state_dir: Path, session_id: str) -> Session:
    path = _session_path(state_dir, session_id)
    if path.exists():
        return Session.from_dict(json.loads(path.read_text(encoding="utf-8")))
    return Session(session_id)


def save_session(state_dir: Path, session: Session) -> None:
    state_dir.mkdir(parents=True, exist_ok=True)
    path = _session_path(state_dir, session.session_id)
    path.write_text(json.dumps(session.to_dict()), encoding="utf-8")


def handle_hook(
    payload: dict,
    policy_path: str | Path,
    state_dir: str | Path,
    notify_url: str | None = None,
) -> dict:
    """Process one PreToolUse payload; returns the hook response JSON."""
    state_dir = Path(state_dir)
    engine = Engine(Policy.from_yaml(policy_path))

    session_id = payload.get("session_id", "default")
    session = load_session(state_dir, session_id)

    call = ToolCall(
        tool=payload.get("tool_name", "unknown"),
        args=payload.get("tool_input", {}) or {},
        agent_id="claude-code",
    )
    decision = engine.check(call, session)

    # Denied calls never execute, so they don't enter history; allowed and
    # "ask" calls are recorded (approximation: an "ask" the human rejects
    # still appears — acceptable for taint/rate purposes, fail-safe direction).
    if decision.action != DENY:
        engine.record(call, session)
        save_session(state_dir, session)

    if notify_url and decision.action != ALLOW:
        from toolgate.notify import WebhookNotifier

        WebhookNotifier(notify_url).notify(call, decision, session)

    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": _DECISION_MAP[decision.action],
            "permissionDecisionReason": f"toolgate: {decision.reason}",
        }
    }
