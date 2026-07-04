import json

from toolgate.adapters.claude_code import handle_hook

POLICY_YAML = """
default: allow
taint_sources: ["WebFetch"]
rules:
  - name: block-credential-reads
    match: ["Read", "Bash"]
    when: { args_regex: "(?i)\\\\.env\\\\b" }
    action: deny
  - name: ask-after-web
    match: ["Write", "Bash"]
    when: { session_tainted: true }
    action: require_approval
"""


def _policy(tmp_path):
    path = tmp_path / "policy.yaml"
    path.write_text(POLICY_YAML, encoding="utf-8")
    return path


def _payload(tool, tool_input, session_id="s1"):
    return {"session_id": session_id, "tool_name": tool, "tool_input": tool_input}


def test_allow_response(tmp_path):
    out = handle_hook(_payload("Glob", {"pattern": "*.py"}), _policy(tmp_path), tmp_path / "state")
    assert out["hookSpecificOutput"]["permissionDecision"] == "allow"


def test_deny_response(tmp_path):
    out = handle_hook(_payload("Read", {"file_path": "C:/app/.env"}), _policy(tmp_path), tmp_path / "state")
    assert out["hookSpecificOutput"]["permissionDecision"] == "deny"


def test_taint_persists_across_invocations(tmp_path):
    policy, state = _policy(tmp_path), tmp_path / "state"

    # First hook invocation: WebFetch taints the session and is persisted.
    handle_hook(_payload("WebFetch", {"url": "https://x.com"}), policy, state)
    saved = json.loads(next(state.glob("*.json")).read_text(encoding="utf-8"))
    assert saved["tainted"] is True

    # Second invocation (fresh process in real life): Write now needs approval.
    out = handle_hook(_payload("Write", {"file_path": "a.txt"}), policy, state)
    assert out["hookSpecificOutput"]["permissionDecision"] == "ask"


def test_sessions_are_isolated(tmp_path):
    policy, state = _policy(tmp_path), tmp_path / "state"
    handle_hook(_payload("WebFetch", {"url": "https://x.com"}, session_id="a"), policy, state)
    out = handle_hook(_payload("Write", {"file_path": "a.txt"}, session_id="b"), policy, state)
    assert out["hookSpecificOutput"]["permissionDecision"] == "allow"
