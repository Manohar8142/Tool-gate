"""The decision engine: evaluate a tool call against policy + session context."""

from __future__ import annotations

import json
import re
from fnmatch import fnmatch

from toolgate.models import Decision, ToolCall
from toolgate.policy import Policy, Rule
from toolgate.session import Session


class Engine:
    def __init__(self, policy: Policy):
        self.policy = policy

    def check(self, call: ToolCall, session: Session) -> Decision:
        """Evaluate without side effects. Call `record` after the call executes."""
        for rule in self.policy.rules:
            if self._rule_fires(rule, call, session):
                reason = rule.reason or f"matched rule '{rule.name}'"
                if rule.when_tainted and session.tainted:
                    reason += f" (session tainted by '{session.taint_source}')"
                return Decision(action=rule.action, rule=rule.name, reason=reason)
        return Decision(
            action=self.policy.default_action,
            rule=None,
            reason="no rule matched; policy default applied",
        )

    def record(self, call: ToolCall, session: Session) -> None:
        """Book-keep an executed call: history + taint propagation."""
        session.record(call)
        if any(fnmatch(call.tool, p) for p in self.policy.taint_sources):
            session.mark_tainted(call.tool)

    def _rule_fires(self, rule: Rule, call: ToolCall, session: Session) -> bool:
        if not any(fnmatch(call.tool, p) for p in rule.match):
            return False
        if rule.when_tainted is not None and session.tainted != rule.when_tainted:
            return False
        if rule.after_tool is not None and not session.has_called(rule.after_tool):
            return False
        if rule.args_regex is not None:
            serialized = json.dumps(call.args, ensure_ascii=False, default=str)
            if not re.search(rule.args_regex, serialized):
                return False
        if rule.max_calls is not None:
            # Count prior matching calls in the window; the current (uncounted)
            # call fires the rule once the limit is reached.
            prior = 0
            for pattern in rule.match:
                prior = max(
                    prior,
                    session.count_calls(
                        pattern,
                        window_seconds=rule.max_calls.window_seconds,
                        now=call.timestamp,
                    ),
                )
            if prior < rule.max_calls.count:
                return False
        return True
