# Integrations

## 1. Claude Code (PreToolUse hook)

Every Claude Code tool call (Bash, Write, Edit, WebFetch, …) can be routed
through toolgate before it executes. Add to `.claude/settings.json` (project)
or `~/.claude/settings.json` (global):

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "*",
        "hooks": [
          {
            "type": "command",
            "command": "toolgate hook --policy D:/startup/toolgate/policies/claude-code.yaml"
          }
        ]
      }
    ]
  }
}
```

Decision mapping: `allow` → runs silently, `deny` → blocked with the rule's
reason, `require_approval` → Claude Code asks the human ("ask").

Session state (history, taint) is stored per Claude Code session under
`~/.toolgate/sessions/`, so a `WebFetch` early in a session correctly arms the
taint rules for every later call.

Try it with the bundled policy: [policies/claude-code.yaml](../policies/claude-code.yaml)
blocks credential-file reads and destructive shell commands, and requires
confirmation for writes after web content has entered the session.

## 2. Any MCP client + server (proxy)

Point your MCP client at the proxy instead of the real server. Claude Desktop
example (`claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "github": {
      "command": "toolgate",
      "args": [
        "proxy",
        "--policy", "D:/startup/toolgate/policies/default.yaml",
        "--audit", "D:/startup/toolgate/audit.jsonl",
        "--",
        "npx", "-y", "@modelcontextprotocol/server-github"
      ]
    }
  }
}
```

The proxy forwards all traffic untouched except `tools/call` requests, which
are checked first. Denied calls are answered by the proxy with an `isError`
result carrying the reason — the server never sees them. Every decision is
appended to the audit log.

## 3. Your own agent loop (library)

```python
from toolgate import Engine, Policy, Session, ToolCall
from toolgate.audit import AuditLog

engine = Engine(Policy.from_yaml("policy.yaml"))
audit = AuditLog("audit.jsonl")
session = Session(user_id)

def guarded_execute(tool_name: str, args: dict):
    call = ToolCall(tool_name, args)
    decision = engine.check(call, session)
    audit.write(call, decision, session)
    if decision.action == "deny":
        return f"Blocked: {decision.reason}"          # feed back to the model
    if decision.action == "require_approval":
        if not ask_human(call, decision.reason):       # your approval UX
            return "Blocked: human declined"
    result = dispatch(tool_name, args)                 # your tool registry
    engine.record(call, session)
    return result
```

LangChain / OpenAI Agents SDK callback adapters are on the roadmap — the
library pattern above works with any framework today.

## 4. One-off policy testing (CLI)

```powershell
toolgate check --policy policies/default.yaml --tool db.query --args '{"sql": "DROP TABLE users"}'
# {"action": "deny", "rule": "block-destructive-sql", ...}   (exit code 1)
```
