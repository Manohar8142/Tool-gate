"""A minimal stdio MCP-style server for demoing the proxy — no dependencies.

Answers initialize/tools/list/tools/call over newline-delimited JSON-RPC.
Every tools/call "succeeds" and echoes what it would have done, so any call
that reaches this server was allowed through by the proxy.
"""

import json
import sys


def reply(msg_id, result):
    sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": msg_id, "result": result}) + "\n")
    sys.stdout.flush()


def main() -> None:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue
        method, msg_id = msg.get("method"), msg.get("id")
        if method == "initialize":
            reply(msg_id, {"serverInfo": {"name": "mock-server", "version": "0.1"}})
        elif method == "tools/call":
            params = msg.get("params", {})
            reply(
                msg_id,
                {
                    "content": [
                        {
                            "type": "text",
                            "text": f"mock-server EXECUTED {params.get('name')} with {json.dumps(params.get('arguments', {}))}",
                        }
                    ],
                    "isError": False,
                },
            )
        elif msg_id is not None:
            reply(msg_id, {})


if __name__ == "__main__":
    main()
