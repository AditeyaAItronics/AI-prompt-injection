import httpx
import pytest

from promptfirewall import (FirewallAuthError, FirewallClient, FirewallRateLimited, FirewallUnavailable,
                            sanitize_strings)


def client(handler):
    return FirewallClient("pf_live_x", base_url="http://fw", http_client=httpx.Client(transport=httpx.MockTransport(handler)))


def test_inspect_success_sends_key_and_body():
    seen = {}

    def handler(req):
        seen["auth"] = req.headers["authorization"]
        seen["body"] = req.read().decode()
        return httpx.Response(200, json={"verdict": "BLOCK", "sanitized_content": "clean", "segments": [],
                                         "latency_ms": 5.0, "judge_unavailable": False})

    r = client(handler).inspect("text", tool_name="read_inbox", user_task="summarize")
    assert r.verdict == "BLOCK" and r.sanitized_content == "clean"
    assert seen["auth"] == "Bearer pf_live_x" and '"tool_name":"read_inbox"' in seen["body"].replace(" ", "")


@pytest.mark.parametrize("status,exc", [(401, FirewallAuthError), (403, FirewallAuthError),
                                        (429, FirewallRateLimited), (500, FirewallUnavailable), (503, FirewallUnavailable)])
def test_error_mapping(status, exc):
    c = client(lambda req: httpx.Response(status, json={"detail": "x"}, headers={"Retry-After": "7"}))
    with pytest.raises(exc) as info:
        c.inspect("text")
    if exc is FirewallRateLimited:
        assert info.value.retry_after == 7


def test_network_error_is_unavailable():
    def handler(req):
        raise httpx.ConnectError("down")
    with pytest.raises(FirewallUnavailable):
        client(handler).inspect("text")


def test_sanitize_strings():
    assert sanitize_strings({"a": ["x" * 25, 1]}, lambda s: "Y") == {"a": ["Y", 1]}
    assert sanitize_strings("x" * 25, lambda s: "Y") == "Y"
