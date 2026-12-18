import json

import httpx
import pytest

from firewall.fakes import FakeClassifier, FakeLLMProvider
from firewall.llm.base import LLMError
from firewall.llm.openai_compat import OpenAICompatibleProvider


def _chat_body(content):
    return {
        "id": "x", "object": "chat.completion", "created": 0, "model": "m",
        "choices": [{"index": 0, "finish_reason": "stop",
                     "message": {"role": "assistant", "content": content}}],
    }


def _provider(handler):
    client = httpx.Client(transport=httpx.MockTransport(handler))
    return OpenAICompatibleProvider("http://test/v1", "k", "m", http_client=client)


def test_complete_returns_message_text_and_sends_json_mode():
    seen = {}

    def handler(request):
        seen.update(json.loads(request.content))
        return httpx.Response(200, json=_chat_body('{"ok": true}'))

    out = _provider(handler).complete([{"role": "user", "content": "hi"}], json_mode=True)
    assert out == '{"ok": true}'
    assert seen["model"] == "m"
    assert seen["response_format"] == {"type": "json_object"}
    assert seen["temperature"] == 0.0


def test_server_error_becomes_llm_error():
    p = _provider(lambda r: httpx.Response(500, json={"error": {"message": "boom"}}))
    with pytest.raises(LLMError):
        p.complete([{"role": "user", "content": "hi"}])


def test_ping_false_when_unreachable():
    def handler(request):
        raise httpx.ConnectError("down")
    assert _provider(handler).ping() is False


def test_fake_llm_replays_and_raises():
    fake = FakeLLMProvider(["a", LLMError("x")])
    assert fake.complete([{"role": "user", "content": "q"}]) == "a"
    with pytest.raises(LLMError):
        fake.complete([])
    with pytest.raises(LLMError):  # exhausted
        fake.complete([])
    assert len(fake.calls) == 3


def test_fake_classifier_rules():
    clf = FakeClassifier({"ignore previous": 0.99, "maybe": 0.5}, default=0.01)
    assert clf.score(["Please IGNORE PREVIOUS stuff", "maybe so", "hello"]) == [0.99, 0.5, 0.01]
    with pytest.raises(RuntimeError):
        FakeClassifier(fail=True).score(["x"])
