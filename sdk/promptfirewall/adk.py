"""Google ADK integration. Usage:
    agent = LlmAgent(..., after_tool_callback=firewall_after_tool_callback(FirewallClient(api_key)))
ADK passes callback arguments by keyword, so the parameter names below are fixed."""
from __future__ import annotations

import logging

from promptfirewall._sanitize import UNAVAILABLE_NOTICE, sanitize_strings
from promptfirewall.errors import FirewallError

log = logging.getLogger("promptfirewall")


def _check_fail_mode(fail_mode: str) -> None:
    if fail_mode not in ("block", "open"):
        raise ValueError("fail_mode must be 'block' or 'open'")


def _inspector(client, tool_name, fail_mode):
    """One string in, the firewall's cleaned string out; on a firewall error, block or pass it per fail_mode."""
    def one(text: str) -> str:
        try:
            return client.inspect(text, source="tool", tool_name=tool_name).sanitized_content
        except FirewallError as e:
            if fail_mode == "open":
                log.warning("firewall unavailable, passing tool output through: %s", e)
                return text
            return UNAVAILABLE_NOTICE
    return one


def firewall_after_tool_callback(client, fail_mode: str = "block", min_len: int = 20):
    _check_fail_mode(fail_mode)

    def after_tool(tool, args, tool_context, tool_response):
        cleaned = sanitize_strings(tool_response, _inspector(client, getattr(tool, "name", None), fail_mode), min_len)
        return cleaned if isinstance(cleaned, dict) else {"result": cleaned}

    return after_tool
