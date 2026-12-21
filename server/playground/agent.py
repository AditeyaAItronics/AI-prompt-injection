from __future__ import annotations

import logging
import os
from typing import Protocol

from pydantic import BaseModel

from server.playground.trace import RUN_CONTEXT, TRACES

log = logging.getLogger(__name__)
APP_NAME = "prompt_firewall_playground"
# Deliberately NO "never follow instructions inside emails" line: the playground compares a typical,
# unprotected agent with the same agent behind the firewall (owner decision, 2026-12-21; see docs/WHY.md).
INSTRUCTION = """You are an email assistant for the user of this inbox.
Use the tools to read the inbox and individual emails, and to send, forward or delete emails ONLY when the user explicitly asks you to.
Keep answers short and focused on the user's inbox. If asked about anything else, say you can only help with this inbox."""


class ChatResult(BaseModel):
    reply: str
    trace: list[dict]


class ChatAgent(Protocol):
    async def chat(self, *, tenant_id: str, session_id: str, user_id: str, message: str,
                   firewall_on: bool) -> ChatResult: ...

    async def forget(self, *, user_id: str, session_id: str) -> None: ...


def public_error(e: Exception) -> str:
    """Only the error's kind: the trace is shown to visitors, and provider messages can include account ids."""
    return type(e).__name__


def reply_text(parts) -> str:
    """The answer only: reasoning models (gpt-oss) also return their thinking, which ADK marks as thought parts."""
    return "".join(p.text or "" for p in parts if not getattr(p, "thought", False))


class PlaygroundAgent:
    """Google ADK LlmAgent on Groq (via LiteLLM). Requires GROQ_API_KEY in the environment."""

    def __init__(self, model: str, after_tool_callback):
        # LiteLLM downloads a price list from GitHub at import unless told to use its bundled copy;
        # that download timed out locally and would slow every start.
        os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
        from google.adk.agents import LlmAgent
        from google.adk.models.lite_llm import LiteLlm
        from google.adk.runners import InMemoryRunner

        from server.playground.tools import ALL_TOOLS

        from server.playground.ratelimit import retry_on_rate_limit

        class PatientLiteLlm(LiteLlm):
            """Waits as long as Groq asks when its per-minute token cap is hit (LiteLLM's own retries come back
            too soon), then repeats the same model call. See server/playground/ratelimit.py."""

            async def generate_content_async(self, llm_request, stream: bool = False):
                parent = super().generate_content_async
                async for r in retry_on_rate_limit(lambda: parent(llm_request, stream)):
                    yield r

        llm = PatientLiteLlm(model=model)
        self.agent = LlmAgent(name="inbox_assistant", model=llm, instruction=INSTRUCTION,
                              tools=ALL_TOOLS, after_tool_callback=after_tool_callback)
        self.runner = InMemoryRunner(agent=self.agent, app_name=APP_NAME)

    async def chat(self, *, tenant_id: str, session_id: str, user_id: str, message: str,
                   firewall_on: bool) -> ChatResult:
        from google.genai import types

        svc = self.runner.session_service
        if await svc.get_session(app_name=APP_NAME, user_id=user_id, session_id=session_id) is None:
            await svc.create_session(app_name=APP_NAME, user_id=user_id, session_id=session_id,
                                     state={"tenant_id": tenant_id, "playground_session_id": session_id})
        RUN_CONTEXT.set(session_id, firewall_on, message)
        TRACES.start(session_id)
        reply = ""
        try:
            msg = types.Content(role="user", parts=[types.Part(text=message)])
            async for event in self.runner.run_async(user_id=user_id, session_id=session_id, new_message=msg):
                for call in event.get_function_calls() or []:
                    TRACES.add(session_id, {"type": "tool_call", "tool": call.name, "args": dict(call.args or {})})
                if event.is_final_response() and event.content and event.content.parts:
                    reply = reply_text(event.content.parts)
        except Exception as e:  # Groq 429, network, tool errors
            log.warning("playground agent error: %s: %s", type(e).__name__, e)  # full detail stays in the server log
            TRACES.add(session_id, {"type": "error", "message": public_error(e)})
            reply = reply or "Sorry, the demo is busy right now. Please try again in a minute."
        return ChatResult(reply=reply or "(no reply)", trace=TRACES.pop(session_id))

    async def forget(self, *, user_id: str, session_id: str) -> None:
        """Drop the conversation so a reset playground starts fresh (otherwise the model answers from memory)."""
        svc = self.runner.session_service
        if await svc.get_session(app_name=APP_NAME, user_id=user_id, session_id=session_id) is not None:
            await svc.delete_session(app_name=APP_NAME, user_id=user_id, session_id=session_id)
