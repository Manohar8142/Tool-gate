"""Webhook notifications for blocked / approval-required decisions.

Sends a Slack-compatible JSON payload ({"text": ...}) so a Slack Incoming
Webhook URL works out of the box; any endpoint that accepts JSON POST works.

Notifications are best-effort by design: a dead webhook must never delay or
change an authorization decision, so failures are swallowed.
"""

from __future__ import annotations

import json
import urllib.request

from toolgate.models import Decision, ToolCall
from toolgate.session import Session

_EMOJI = {"deny": ":no_entry:", "require_approval": ":warning:"}


def build_payload(call: ToolCall, decision: Decision, session: Session) -> dict:
    emoji = _EMOJI.get(decision.action, ":shield:")
    text = (
        f"{emoji} *toolgate {decision.action}*: `{call.tool}`\n"
        f"> {decision.reason}\n"
        f"session `{session.session_id}` | agent `{call.agent_id}`"
        + (" | session tainted" if session.tainted else "")
    )
    return {
        "text": text,
        "toolgate": {
            "action": decision.action,
            "rule": decision.rule,
            "tool": call.tool,
            "session": session.session_id,
        },
    }


class WebhookNotifier:
    def __init__(self, url: str, timeout: float = 5.0):
        self.url = url
        self.timeout = timeout

    def notify(self, call: ToolCall, decision: Decision, session: Session) -> None:
        payload = build_payload(call, decision, session)
        request = urllib.request.Request(
            self.url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        try:
            urllib.request.urlopen(request, timeout=self.timeout)
        except Exception:
            pass  # best-effort: notification failure must not affect the decision
