import json

import toolgate.notify as notify_mod
from toolgate import Decision, Session, ToolCall
from toolgate.notify import WebhookNotifier, build_payload


def test_payload_contents():
    session = Session("s1")
    session.mark_tainted("web.fetch")
    payload = build_payload(
        ToolCall("email.send", {"to": "a@b.com"}),
        Decision(action="require_approval", rule="r1", reason="taint"),
        session,
    )
    assert "email.send" in payload["text"]
    assert "taint" in payload["text"]
    assert payload["toolgate"]["action"] == "require_approval"
    assert payload["toolgate"]["rule"] == "r1"


def test_notify_posts_json(monkeypatch):
    captured = {}

    def fake_urlopen(request, timeout=None):
        captured["url"] = request.full_url
        captured["body"] = json.loads(request.data.decode("utf-8"))

    monkeypatch.setattr(notify_mod.urllib.request, "urlopen", fake_urlopen)
    notifier = WebhookNotifier("https://hooks.example.com/x")
    notifier.notify(ToolCall("db.query", {}), Decision(action="deny", reason="nope"), Session("s"))
    assert captured["url"] == "https://hooks.example.com/x"
    assert captured["body"]["toolgate"]["tool"] == "db.query"


def test_notify_swallows_failures(monkeypatch):
    def broken_urlopen(request, timeout=None):
        raise OSError("webhook down")

    monkeypatch.setattr(notify_mod.urllib.request, "urlopen", broken_urlopen)
    notifier = WebhookNotifier("https://hooks.example.com/x")
    notifier.notify(ToolCall("db.query", {}), Decision(action="deny"), Session("s"))
