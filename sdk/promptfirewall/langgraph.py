"""LangChain / LangGraph integration: wrap any tool so its output is inspected."""
from __future__ import annotations

from promptfirewall._sanitize import sanitize_strings
from promptfirewall.adk import _check_fail_mode, _inspector


def protect_tool(tool, client, fail_mode: str = "block", min_len: int = 20):
    _check_fail_mode(fail_mode)
    from langchain_core.tools import StructuredTool

    inspect_one = _inspector(client, tool.name, fail_mode)

    def _run(**kwargs):
        return sanitize_strings(tool.invoke(kwargs), inspect_one, min_len)

    return StructuredTool.from_function(func=_run, name=tool.name, description=tool.description,
                                        args_schema=tool.args_schema)
