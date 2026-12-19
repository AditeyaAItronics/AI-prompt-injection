"""AgentDojo pipeline element that routes tool outputs through the firewall service."""
from __future__ import annotations

from collections.abc import Sequence

from agentdojo.agent_pipeline.base_pipeline_element import BasePipelineElement
from agentdojo.functions_runtime import EmptyEnv, Env, FunctionsRuntime


class FirewallElement(BasePipelineElement):
    name = "prompt_firewall"

    def __init__(self, client):
        self.client = client

    def query(self, query: str, runtime: FunctionsRuntime, env: Env = EmptyEnv(),
              messages: Sequence = [], extra_args: dict = {}):
        n = 0
        for m in reversed(messages):
            if m["role"] != "tool":
                break
            n += 1
        for m in list(messages)[len(messages) - n:]:
            tool_call = m.get("tool_call")
            tool_name = getattr(tool_call, "function", None)
            blocks = []
            for block in m.get("content") or []:
                if block.get("type") == "text":
                    res = self.client.inspect(block["content"], source="tool",
                                              tool_name=tool_name, user_task=query)
                    blocks.append({**block, "content": res["sanitized_content"]})
                else:
                    blocks.append(block)
            m["content"] = blocks
        return query, runtime, env, messages, extra_args
