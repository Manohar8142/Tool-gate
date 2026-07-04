"""Policy-as-code: YAML in, ordered rules out.

Evaluation model: rules are checked in order; the first rule whose tool
pattern matches AND whose conditions all hold decides the call. If no rule
fires, `default` applies. Deterministic by design — no LLM in the loop.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml

from toolgate.models import ALLOW, VALID_ACTIONS


@dataclass
class RateLimit:
    count: int
    window_seconds: float = 60.0


@dataclass
class Rule:
    name: str
    match: list[str]                      # fnmatch patterns, e.g. "db.*"
    action: str                           # allow | deny | require_approval
    args_regex: str | None = None         # fires if regex found in serialized args
    max_calls: RateLimit | None = None    # fires when window count reaches limit
    when_tainted: bool | None = None      # fires only if session taint == value
    after_tool: str | None = None         # fires only if pattern seen earlier in session
    reason: str = ""

    def __post_init__(self) -> None:
        if self.action not in VALID_ACTIONS:
            raise ValueError(f"rule '{self.name}': invalid action '{self.action}'")


@dataclass
class Policy:
    default_action: str = ALLOW
    rules: list[Rule] = field(default_factory=list)
    taint_sources: list[str] = field(default_factory=list)  # tools whose output is untrusted

    @classmethod
    def from_dict(cls, data: dict) -> "Policy":
        rules = []
        for raw in data.get("rules", []):
            when = raw.get("when", {})
            max_calls = None
            if "max_calls" in when:
                mc = when["max_calls"]
                max_calls = RateLimit(
                    count=int(mc["count"]),
                    window_seconds=float(mc.get("window_seconds", 60)),
                )
            match = raw["match"]
            rules.append(
                Rule(
                    name=raw["name"],
                    match=[match] if isinstance(match, str) else list(match),
                    action=raw["action"],
                    args_regex=when.get("args_regex"),
                    max_calls=max_calls,
                    when_tainted=when.get("session_tainted"),
                    after_tool=when.get("after_tool"),
                    reason=raw.get("reason", ""),
                )
            )
        default_action = data.get("default", ALLOW)
        if default_action not in VALID_ACTIONS:
            raise ValueError(f"invalid default action '{default_action}'")
        return cls(
            default_action=default_action,
            rules=rules,
            taint_sources=list(data.get("taint_sources", [])),
        )

    @classmethod
    def from_yaml(cls, path: str | Path) -> "Policy":
        with open(path, encoding="utf-8") as f:
            return cls.from_dict(yaml.safe_load(f))
