# toolgate

[![CI](https://github.com/Manohar8142/Tool-gate/actions/workflows/ci.yml/badge.svg)](https://github.com/Manohar8142/Tool-gate/actions/workflows/ci.yml)

**Runtime per-action authorization for AI agent tool calls.**

Agents today authenticate (layer 1) and get API-scoped permissions (layer 2). What's missing —
and what prompt-injection exploits walk straight through — is **layer 3: should *this specific
tool call* execute, given everything that happened earlier in the session?**

toolgate is a small, deterministic policy engine that sits at the agent ↔ tool boundary and
answers that question in microseconds. No LLM in the decision loop. Policies are YAML.
Self-hostable everywhere, embeddable anywhere.

```
agent ──► toolgate.check(call, session) ──► allow │ deny │ require_approval ──► tool
```

## Why not just RBAC?

Static tool-level RBAC ("this agent may use `db.query`") can't see:

- **Volume**: the 6th database query in a minute when the session started with a weather question.
- **Sequence**: a file write that only became dangerous because a `web.fetch` ran first.
- **Taint**: once untrusted content (web pages, inbound email) enters the model's context,
  outbound actions (email, HTTP POST, file writes) are how prompt injection exfiltrates data.
  toolgate tracks taint per-session and locks the sinks.

## Install & see it work in 30 seconds

```powershell
git clone https://github.com/Manohar8142/Tool-gate.git
cd Tool-gate
pip install -e .[dev]
pytest                          # 21 tests

python examples/demo_agent.py   # watch a prompt-injected agent get contained
python examples/demo_proxy.py   # same attack, blocked at the MCP proxy layer
```

## Three ways to use it

**1. Guard Claude Code** (PreToolUse hook — blocks credential reads, destructive
shell commands, asks before writes once web content entered the session):

```json
{
  "hooks": {
    "PreToolUse": [{
      "matcher": "*",
      "hooks": [{ "type": "command", "command": "toolgate hook --policy policies/claude-code.yaml" }]
    }]
  }
}
```

**2. Guard any MCP server** (drop-in proxy, works with Claude Desktop, Cursor, any MCP client):

```json
{
  "mcpServers": {
    "github": {
      "command": "toolgate",
      "args": ["proxy", "--policy", "policies/default.yaml", "--audit", "audit.jsonl",
               "--", "npx", "-y", "@modelcontextprotocol/server-github"]
    }
  }
}
```

**3. Embed in your own agent:**

```python
from toolgate import Engine, Policy, Session, ToolCall

engine = Engine(Policy.from_yaml("policies/default.yaml"))
session = Session("user-42")

decision = engine.check(ToolCall("db.query", {"sql": "DROP TABLE users;"}), session)
print(decision.action, "-", decision.reason)
# deny - destructive SQL is never allowed from an agent
```

## Policy example

```yaml
default: allow

taint_sources: ["web.fetch", "email.read*"]   # tools whose output is untrusted

rules:
  - name: no-exfil-after-untrusted-content
    match: ["email.send", "http.post", "fs.write"]
    when: { session_tainted: true }
    action: require_approval

  - name: db-query-burst
    match: "db.query"
    when: { max_calls: { count: 5, window_seconds: 60 } }
    action: require_approval

  - name: deploys-need-a-human
    match: "deploy.*"
    action: require_approval
```

Rules are evaluated top-down; first firing rule wins; otherwise `default` applies.
Full schema: [docs/policy-reference.md](docs/policy-reference.md).

## Documentation

- [Architecture & design principles](docs/architecture.md)
- [Policy reference](docs/policy-reference.md)
- [Integrations: Claude Code, MCP proxy, library](docs/integrations.md)
- [Reading list — the research behind the thesis](docs/reading-list.md)
- [Business pitch](PITCH.md)

## Roadmap

- [x] Core engine: YAML policies, session context, taint tracking, rate/sequence rules
- [x] JSONL audit log (every decision, allows included)
- [x] Claude Code `PreToolUse` hook adapter with persistent sessions
- [x] MCP stdio proxy for any client/server pair
- [x] CLI: `toolgate check | hook | proxy`
- [x] Webhook notifications (`--notify-url`, Slack-compatible) on blocked calls
- [x] CI: pytest on Python 3.11–3.13 for every push
- [ ] Interactive approval flow (approve/reject from Slack) for `require_approval` in the proxy
- [ ] LangChain / OpenAI Agents SDK callbacks
- [ ] Tool-description pinning (rug-pull detection)
- [ ] Policy test harness: replay recorded traces against a policy before deploying it
- [ ] Hosted control plane: fleet policies, audit search, compliance reports

## License

Apache-2.0
