# Architecture

## The problem toolgate solves

Agent authorization is a three-layer problem:

| Layer | Question | Status in the industry |
| ----- | -------- | ---------------------- |
| 1. Authentication | Who is this agent? | Solved (API keys, OAuth, workload identity) |
| 2. API authorization | Which endpoints/tools may it ever use? | Solved (scopes, RBAC) |
| 3. **Action authorization** | **Should *this specific call* execute right now, in this context?** | **Unsolved — this is toolgate** |

Prompt injection attacks pass layers 1 and 2 legitimately: the agent is who it
says it is and is allowed to use the tool. The attack lives entirely in *when*
and *in what sequence* tools get called. Only a context-aware layer 3 stops it.

## Components

```
                       ┌──────────────────────────────────────────┐
                       │                toolgate                   │
  agent / MCP client   │  ┌────────┐   ┌─────────┐   ┌─────────┐  │    tools /
 ──── tool call ──────►│  │ Policy │──►│ Engine  │◄──│ Session │  │──► MCP server
                       │  │ (YAML) │   │ .check()│   │ context │  │
                       │  └────────┘   └────┬────┘   └─────────┘  │
                       │                    ▼                      │
                       │              ┌──────────┐                 │
                       │              │ AuditLog │ (JSONL)         │
                       │              └──────────┘                 │
                       └──────────────────────────────────────────┘
                          decision: allow / deny / require_approval
```

- **Policy** ([policy.py](../toolgate/policy.py)) — ordered YAML rules; first
  firing rule wins, else the default applies. Loading is the only I/O.
- **Session** ([session.py](../toolgate/session.py)) — per-session call
  history, rolling rate windows, and the taint flag. Serializable to JSON so
  short-lived processes (hooks) can persist it between invocations.
- **Engine** ([engine.py](../toolgate/engine.py)) — pure decision function:
  `check(call, session) -> Decision`. Zero side effects; `record()` does the
  bookkeeping after a call actually executes.
- **AuditLog** ([audit.py](../toolgate/audit.py)) — append-only JSONL, one
  line per decision, including allows. Incident reconstruction + compliance.

## Entry points

Same engine, three surfaces:

1. **Library** — `engine.check(call, session)` embedded in your own agent loop.
2. **Claude Code hook** ([adapters/claude_code.py](../toolgate/adapters/claude_code.py))
   — a `PreToolUse` hook process per tool call; sessions persisted to
   `~/.toolgate/sessions/`.
3. **MCP proxy** ([proxy.py](../toolgate/proxy.py)) — wraps any stdio MCP
   server; intercepts `tools/call`, passes everything else through.

## Design principles

- **Deterministic.** No LLM in the decision path. Decisions are reproducible,
  explainable ("rule X, reason Y"), auditable, and cost nothing per call. An
  LLM-based judge can be *added* as a rule type later, but the floor is
  deterministic.
- **Context-aware.** The unit of judgment is not the call, it's the
  trajectory: volume (`max_calls`), ordering (`after_tool`), and information
  flow (`taint_sources` → `session_tainted`).
- **Taint is sticky.** Once untrusted content enters the model's context there
  is no reliable way to un-see it, so taint lasts for the session.
- **Fail closed at the sinks.** The dangerous end of prompt injection is
  exfiltration/mutation (email, HTTP POST, file writes, shell). Policies gate
  the sinks rather than trying to detect the injection itself — detection is
  probabilistic, gating is not.
- **Embeddable over infrastructural.** toolgate is a library first; the proxy
  and hook are thin shells. Gateways can embed it; teams don't need to adopt
  new infrastructure to get layer-3 authorization.
