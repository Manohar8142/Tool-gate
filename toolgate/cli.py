"""toolgate CLI.

  toolgate check --policy p.yaml --tool db.query --args "{\"sql\": \"...\"}"
  toolgate hook  --policy p.yaml [--state-dir DIR]        (Claude Code PreToolUse)
  toolgate proxy --policy p.yaml [--audit log.jsonl] -- <mcp server command...>
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from toolgate.audit import AuditLog
from toolgate.engine import Engine
from toolgate.models import ToolCall
from toolgate.policy import Policy
from toolgate.session import Session

DEFAULT_STATE_DIR = Path.home() / ".toolgate" / "sessions"


def cmd_check(args: argparse.Namespace) -> int:
    engine = Engine(Policy.from_yaml(args.policy))
    call = ToolCall(tool=args.tool, args=json.loads(args.args))
    decision = engine.check(call, Session("cli"))
    print(json.dumps({"action": decision.action, "rule": decision.rule, "reason": decision.reason}, indent=2))
    return 0 if decision.allowed else 1


def cmd_hook(args: argparse.Namespace) -> int:
    from toolgate.adapters.claude_code import handle_hook

    payload = json.load(sys.stdin)
    response = handle_hook(payload, args.policy, args.state_dir, notify_url=args.notify_url)
    print(json.dumps(response))
    return 0


def cmd_proxy(args: argparse.Namespace, server_cmd: list[str]) -> int:
    from toolgate.notify import WebhookNotifier
    from toolgate.proxy import MCPProxy

    if not server_cmd:
        print("proxy: missing server command after '--'", file=sys.stderr)
        return 2
    audit = AuditLog(args.audit) if args.audit else None
    notifier = WebhookNotifier(args.notify_url) if args.notify_url else None
    proxy = MCPProxy(
        Engine(Policy.from_yaml(args.policy)), server_cmd, audit=audit, notifier=notifier
    )
    return proxy.run()


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv

    # argparse mangles everything after '--', so split the proxy server
    # command off before parsing.
    server_cmd: list[str] = []
    if "--" in argv:
        split = argv.index("--")
        argv, server_cmd = argv[:split], argv[split + 1 :]

    parser = argparse.ArgumentParser(prog="toolgate")
    sub = parser.add_subparsers(dest="command", required=True)

    p_check = sub.add_parser("check", help="evaluate a single tool call against a policy")
    p_check.add_argument("--policy", required=True)
    p_check.add_argument("--tool", required=True)
    p_check.add_argument("--args", default="{}")

    p_hook = sub.add_parser("hook", help="Claude Code PreToolUse hook (JSON on stdin)")
    p_hook.add_argument("--policy", required=True)
    p_hook.add_argument("--state-dir", default=str(DEFAULT_STATE_DIR))
    p_hook.add_argument("--notify-url", help="webhook URL notified on deny/ask decisions")

    p_proxy = sub.add_parser("proxy", help="MCP stdio proxy: toolgate proxy --policy p.yaml -- <server cmd>")
    p_proxy.add_argument("--policy", required=True)
    p_proxy.add_argument("--audit", help="path to JSONL audit log")
    p_proxy.add_argument("--notify-url", help="webhook URL notified on blocked calls")

    args = parser.parse_args(argv)
    if args.command == "check":
        return cmd_check(args)
    if args.command == "hook":
        return cmd_hook(args)
    if args.command == "proxy":
        return cmd_proxy(args, server_cmd)
    return 2


if __name__ == "__main__":
    sys.exit(main())
