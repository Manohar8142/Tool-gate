import json

from toolgate import Decision, Session, ToolCall
from toolgate.audit import AuditLog


def test_audit_writes_jsonl(tmp_path):
    log = AuditLog(tmp_path / "audit.jsonl")
    session = Session("s1")
    call = ToolCall("db.query", {"sql": "SELECT 1"})
    decision = Decision(action="deny", rule="r1", reason="test")

    log.write(call, decision, session)
    log.write(call, Decision(action="allow"), session)

    lines = (tmp_path / "audit.jsonl").read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 2
    first = json.loads(lines[0])
    assert first["tool"] == "db.query"
    assert first["action"] == "deny"
    assert first["rule"] == "r1"
    assert "ts" in first
