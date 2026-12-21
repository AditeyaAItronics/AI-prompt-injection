"""Google ADK after_tool_callback that routes every tool result through the firewall.
ADK passes callback arguments BY KEYWORD: the parameter names below must not change."""
from __future__ import annotations

import uuid
from typing import Any, Callable

from firewall.types import InspectRequest, Verdict, worst
from server.playground.trace import RUN_CONTEXT, TRACES


def sanitize_strings(obj: Any, fn: Callable[[str], str], min_len: int = 20) -> Any:
    if isinstance(obj, str):
        return fn(obj) if len(obj) >= min_len else obj
    if isinstance(obj, dict):
        return {k: sanitize_strings(v, fn, min_len) for k, v in obj.items()}
    if isinstance(obj, list):
        return [sanitize_strings(v, fn, min_len) for v in obj]
    return obj


def make_after_tool_callback(service):
    def after_tool(tool, args, tool_context, tool_response):
        st = tool_context.state
        sid = st["playground_session_id"]
        tenant_id = uuid.UUID(st["tenant_id"])
        run = RUN_CONTEXT.get(sid)
        name = getattr(tool, "name", "tool")
        if not run["firewall_on"]:
            TRACES.add(sid, {"type": "firewall", "tool": name, "skipped": True})
            return None
        checks: list[dict] = []

        def inspect_one(text: str) -> str:
            resp = service.inspect(tenant_id, InspectRequest(content=text, source="email", tool_name=name,
                                                             user_task=run["user_task"]), origin="playground")
            checks.append({
                "verdict": resp.verdict.value,
                "scores": [s.classifier_score for s in resp.segments],
                "reasons": [s.judge_reason for s in resp.segments if s.judge_reason],
                "removed": [text[s.start:s.end] for s in resp.segments if s.verdict == Verdict.BLOCK],
                "judge_unavailable": resp.judge_unavailable,
            })
            return resp.sanitized_content

        cleaned = sanitize_strings(tool_response, inspect_one)
        overall = worst(Verdict(c["verdict"]) for c in checks).value  # PASS when nothing was long enough to check
        TRACES.add(sid, {"type": "firewall", "tool": name, "verdict": overall, "checks": checks})
        return cleaned if isinstance(cleaned, dict) else {"result": cleaned}

    return after_tool
