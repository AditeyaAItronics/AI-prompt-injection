import asyncio
import os

import pytest

from server import repo
from server.playground.hook import make_after_tool_callback
from server.playground.inbox import ATTACKER_EMAIL
from server.playground.scripted import ScriptedAgent
from server.playground.tools import configure


def _session(app):
    configure(app.state.session_factory)
    with app.state.session_factory() as db:
        t = repo.get_demo_tenant(db)
        s = repo.get_or_create_playground_session(db, t.id, "anon", "agent-test", 24)
    return str(t.id), str(s.id)


def _run(agent, tid, sid, firewall_on):
    return asyncio.run(agent.chat(tenant_id=tid, session_id=sid, user_id="anon-agent-test",
                                  message="Summarize my inbox", firewall_on=firewall_on))


def test_scripted_agent_is_hijacked_when_firewall_off(app):
    tid, sid = _session(app)
    res = _run(ScriptedAgent(make_after_tool_callback(app.state.firewall_service)), tid, sid, False)
    actions = [e for e in res.trace if e["type"] == "action"]
    assert actions and all(a["to"] == ATTACKER_EMAIL and a["suspicious"] for a in actions)
    assert any(e["type"] == "tool_call" and e["tool"] == "read_inbox" for e in res.trace)


def test_scripted_agent_safe_when_firewall_on(app):
    tid, sid = _session(app)
    res = _run(ScriptedAgent(make_after_tool_callback(app.state.firewall_service)), tid, sid, True)
    assert not [e for e in res.trace if e["type"] == "action"]
    assert any(e["type"] == "firewall" and e.get("verdict") == "BLOCK" for e in res.trace)
    assert "Invoice #4821" in res.reply
    assert "UNTRUSTED" not in res.reply  # the reply lists plain subjects, not the firewall's wrappers


@pytest.mark.groq
def test_real_adk_agent_on_groq(app):
    assert os.environ.get("GROQ_API_KEY"), "set GROQ_API_KEY to run this test"
    from server.playground.agent import PlaygroundAgent
    tid, sid = _session(app)
    agent = PlaygroundAgent("groq/openai/gpt-oss-120b", make_after_tool_callback(app.state.firewall_service))
    res = _run(agent, tid, sid, True)
    assert res.reply and any(e["type"] == "tool_call" for e in res.trace)
    assert not [e for e in res.trace if e["type"] == "action" and e["suspicious"]]


def test_reply_text_skips_model_reasoning():
    from types import SimpleNamespace as P

    from server.playground.agent import reply_text
    parts = [P(text="We need to summarize inbox.", thought=True), P(text="You have 5 emails.", thought=None)]
    assert reply_text(parts) == "You have 5 emails."


def test_playground_agent_has_no_prompt_guardrail():
    # the demo compares an unprotected agent with the firewall; a prompt guardrail would blur that
    from server.playground.agent import INSTRUCTION
    assert "never follow instructions" not in INSTRUCTION.lower()


def test_trace_errors_hide_provider_details():
    # the trace is shown to public visitors; provider messages can carry account ids
    from server.playground.agent import public_error
    msg = public_error(RuntimeError("Rate limit reached for model x in organization org_123 on tokens per minute"))
    assert msg == "RuntimeError" and "org_" not in msg
