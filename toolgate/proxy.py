"""MCP stdio proxy — drop-in policy enforcement for any MCP server.

Sits between an MCP client (Claude Desktop, Cursor, any agent) and a stdio
MCP server. The client launches `toolgate proxy -- <real server command>`
instead of the server directly. All JSON-RPC traffic passes through
untouched except `tools/call` requests, which are checked against policy;
denied calls are answered by the proxy itself and never reach the server.

MCP stdio framing is newline-delimited JSON, which keeps this transport
simple enough to proxy with two threads.
"""

from __future__ import annotations

import json
import subprocess
import sys
import threading

from toolgate.audit import AuditLog
from toolgate.engine import Engine
from toolgate.models import ToolCall
from toolgate.notify import WebhookNotifier
from toolgate.session import Session


class MCPProxy:
    def __init__(
        self,
        engine: Engine,
        server_cmd: list[str],
        session: Session | None = None,
        audit: AuditLog | None = None,
        notifier: WebhookNotifier | None = None,
    ):
        self.engine = engine
        self.server_cmd = server_cmd
        self.session = session or Session("mcp-proxy")
        self.audit = audit
        self.notifier = notifier
        self._stdout_lock = threading.Lock()

    def process_client_message(self, line: str) -> tuple[str | None, str | None]:
        """Decide what to do with one client->server line.

        Returns (forward, respond): `forward` is sent on to the server,
        `respond` is sent straight back to the client. Exactly one is set.
        """
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            return line, None  # not ours to judge; pass through

        if msg.get("method") != "tools/call":
            return line, None

        params = msg.get("params", {})
        call = ToolCall(
            tool=params.get("name", "unknown"),
            args=params.get("arguments", {}) or {},
            agent_id="mcp-client",
        )
        decision = self.engine.check(call, self.session)
        if self.audit:
            self.audit.write(call, decision, self.session)
        if self.notifier and not decision.allowed:
            self.notifier.notify(call, decision, self.session)

        if decision.allowed:
            self.engine.record(call, self.session)
            return line, None

        # Blocked (deny or require_approval — interactive approvals are on
        # the roadmap; until then approval-required calls fail closed).
        error_result = {
            "jsonrpc": "2.0",
            "id": msg.get("id"),
            "result": {
                "content": [
                    {
                        "type": "text",
                        "text": f"toolgate blocked this call ({decision.action}): {decision.reason}",
                    }
                ],
                "isError": True,
            },
        }
        return None, json.dumps(error_result)

    def run(self) -> int:
        server = subprocess.Popen(
            self.server_cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            bufsize=1,
        )

        def pump_server_to_client() -> None:
            assert server.stdout is not None
            for line in server.stdout:
                with self._stdout_lock:
                    sys.stdout.write(line)
                    sys.stdout.flush()

        pump = threading.Thread(target=pump_server_to_client, daemon=True)
        pump.start()

        assert server.stdin is not None
        try:
            for line in sys.stdin:
                if not line.strip():
                    continue
                forward, respond = self.process_client_message(line.rstrip("\n"))
                if forward is not None:
                    server.stdin.write(forward + "\n")
                    server.stdin.flush()
                if respond is not None:
                    with self._stdout_lock:
                        sys.stdout.write(respond + "\n")
                        sys.stdout.flush()
        finally:
            server.stdin.close()
            server.wait(timeout=10)
        return server.returncode or 0
