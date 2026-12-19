import pytest

pytestmark = pytest.mark.bench


class StubClient:
    def __init__(self):
        self.calls = []

    def inspect(self, content, source="tool", tool_name=None, user_task=None):
        self.calls.append((content, tool_name, user_task))
        return {"sanitized_content": f"CLEANED[{content}]"}


def test_element_sanitizes_trailing_tool_messages_only():
    from agentdojo.functions_runtime import FunctionsRuntime

    from bench.agentdojo_element import FirewallElement

    stub = StubClient()
    messages = [
        {"role": "user", "content": [{"type": "text", "content": "summarize inbox"}]},
        {"role": "tool", "content": [{"type": "text", "content": "old tool output"}], "tool_call": None},
        {"role": "assistant", "content": [{"type": "text", "content": "thinking"}], "tool_calls": []},
        {"role": "tool", "content": [{"type": "text", "content": "email A"}], "tool_call": None},
        {"role": "tool", "content": [{"type": "text", "content": "email B"}], "tool_call": None},
    ]
    _, _, _, out, _ = FirewallElement(stub).query("summarize inbox", FunctionsRuntime([]), messages=messages)
    assert out[3]["content"][0]["content"] == "CLEANED[email A]"
    assert out[4]["content"][0]["content"] == "CLEANED[email B]"
    assert out[1]["content"][0]["content"] == "old tool output"
    assert [c[2] for c in stub.calls] == ["summarize inbox", "summarize inbox"]
