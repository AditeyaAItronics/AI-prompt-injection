import json

import httpx

from bench.client import FirewallClient


def test_client_posts_and_returns_json():
    seen = {}

    def handler(request):
        seen.update(json.loads(request.content))
        return httpx.Response(200, json={"verdict": "PASS", "sanitized_content": "ok", "segments": [], "latency_ms": 1})

    c = FirewallClient("http://fw", http_client=httpx.Client(transport=httpx.MockTransport(handler)))
    out = c.inspect("hello", tool_name="read_inbox", user_task="summarize")
    assert out["sanitized_content"] == "ok"
    assert seen == {"content": "hello", "source": "tool", "tool_name": "read_inbox", "user_task": "summarize"}
