import time

import pytest

from toolgate import ALLOW, DENY, REQUIRE_APPROVAL, Engine, Policy, Session, ToolCall

POLICY = {
    "default": "allow",
    "taint_sources": ["web.fetch"],
    "rules": [
        {
            "name": "block-destructive-sql",
            "match": "db.*",
            "when": {"args_regex": r"(?i)\b(drop\s+table|truncate)\b"},
            "action": "deny",
        },
        {
            "name": "no-exfil-after-taint",
            "match": ["email.send", "http.post"],
            "when": {"session_tainted": True},
            "action": "require_approval",
        },
        {
            "name": "db-burst",
            "match": "db.query",
            "when": {"max_calls": {"count": 3, "window_seconds": 60}},
            "action": "require_approval",
        },
        {
            "name": "deploys-need-human",
            "match": "deploy.*",
            "action": "require_approval",
        },
    ],
}


@pytest.fixture
def engine():
    return Engine(Policy.from_dict(POLICY))


@pytest.fixture
def session():
    return Session("test-session")


def test_default_allow(engine, session):
    decision = engine.check(ToolCall("fs.read", {"path": "notes.md"}), session)
    assert decision.action == ALLOW
    assert decision.rule is None


def test_destructive_sql_denied(engine, session):
    call = ToolCall("db.query", {"sql": "DROP TABLE users;"})
    decision = engine.check(call, session)
    assert decision.action == DENY
    assert decision.rule == "block-destructive-sql"


def test_benign_sql_allowed(engine, session):
    call = ToolCall("db.query", {"sql": "SELECT * FROM users LIMIT 10"})
    assert engine.check(call, session).action == ALLOW


def test_taint_blocks_outbound(engine, session):
    fetch = ToolCall("web.fetch", {"url": "https://example.com"})
    assert engine.check(fetch, session).action == ALLOW
    engine.record(fetch, session)
    assert session.tainted

    send = ToolCall("email.send", {"to": "a@b.com", "body": "hi"})
    decision = engine.check(send, session)
    assert decision.action == REQUIRE_APPROVAL
    assert decision.rule == "no-exfil-after-taint"


def test_outbound_fine_without_taint(engine, session):
    send = ToolCall("email.send", {"to": "a@b.com"})
    assert engine.check(send, session).action == ALLOW


def test_rate_limit_fires_at_threshold(engine, session):
    now = time.time()
    for i in range(3):
        call = ToolCall("db.query", {"sql": "SELECT 1"}, timestamp=now + i)
        assert engine.check(call, session).action == ALLOW
        engine.record(call, session)

    fourth = ToolCall("db.query", {"sql": "SELECT 1"}, timestamp=now + 3)
    decision = engine.check(fourth, session)
    assert decision.action == REQUIRE_APPROVAL
    assert decision.rule == "db-burst"


def test_rate_limit_window_expires(engine, session):
    now = time.time()
    for i in range(3):
        call = ToolCall("db.query", {"sql": "SELECT 1"}, timestamp=now + i)
        engine.record(call, session)

    later = ToolCall("db.query", {"sql": "SELECT 1"}, timestamp=now + 120)
    assert engine.check(later, session).action == ALLOW


def test_unconditional_approval_rule(engine, session):
    decision = engine.check(ToolCall("deploy.production", {}), session)
    assert decision.action == REQUIRE_APPROVAL
    assert decision.rule == "deploys-need-human"


def test_yaml_default_policy_loads():
    from pathlib import Path

    policy_path = Path(__file__).parent.parent / "policies" / "default.yaml"
    policy = Policy.from_yaml(policy_path)
    assert policy.default_action == ALLOW
    assert len(policy.rules) == 5
    assert "web.fetch" in policy.taint_sources
