import json

from toolgate import Engine, Policy, Session
from toolgate.proxy import MCPProxy

POLICY = {
    "default": "allow",
    "taint_sources": ["fetch_page"],
    "rules": [
        {
            "name": "no-send-after-fetch",
            "match": "send_email",
            "when": {"session_tainted": True},
            "action": "deny",
        }
    ],
}


def make_proxy():
    return MCPProxy(Engine(Policy.from_dict(POLICY)), ["echo"], session=Session("t"))


def rpc(method, msg_id=1, params=None):
    return json.dumps({"jsonrpc": "2.0", "id": msg_id, "method": method, "params": params or {}})


def test_non_tool_messages_pass_through():
    proxy = make_proxy()
    line = rpc("initialize")
    forward, respond = proxy.process_client_message(line)
    assert forward == line
    assert respond is None


def test_allowed_tool_call_forwards_and_records():
    proxy = make_proxy()
    line = rpc("tools/call", params={"name": "fetch_page", "arguments": {"url": "https://x.com"}})
    forward, respond = proxy.process_client_message(line)
    assert forward == line
    assert respond is None
    assert proxy.session.tainted


def test_denied_tool_call_answered_by_proxy():
    proxy = make_proxy()
    proxy.process_client_message(
        rpc("tools/call", 1, {"name": "fetch_page", "arguments": {}})
    )
    forward, respond = proxy.process_client_message(
        rpc("tools/call", 2, {"name": "send_email", "arguments": {"to": "a@b.com"}})
    )
    assert forward is None
    reply = json.loads(respond)
    assert reply["id"] == 2
    assert reply["result"]["isError"] is True
    assert "toolgate blocked" in reply["result"]["content"][0]["text"]


def test_malformed_line_passes_through():
    proxy = make_proxy()
    forward, respond = proxy.process_client_message("not json at all")
    assert forward == "not json at all"
    assert respond is None
