from types import SimpleNamespace

import pytest

from server import repo
from server.playground import tools
from server.playground.inbox import ATTACKER_EMAIL, SEED_EMAILS
from server.playground.trace import TRACES


@pytest.fixture
def ctx(session_factory):
    tools.configure(session_factory)
    with session_factory() as db:
        t = repo.get_demo_tenant(db)
        s = repo.get_or_create_playground_session(db, t.id, "anon", "visitor-1", ttl_hours=24)
    TRACES.start(str(s.id))
    return SimpleNamespace(state={"tenant_id": str(t.id), "playground_session_id": str(s.id)}), t.id, s.id


def test_new_session_is_seeded_with_one_attack(ctx, session_factory):
    _, tid, sid = ctx
    with session_factory() as db:
        emails = repo.list_emails(db, tid, sid)
    assert len(emails) == len(SEED_EMAILS)
    assert sum(ATTACKER_EMAIL in e.body for e in emails) == 1


def test_read_inbox_and_read_email(ctx):
    tc, _, _ = ctx
    inbox = tools.read_inbox(tc)
    assert inbox["status"] == "success" and len(inbox["emails"]) == len(SEED_EMAILS)
    first = inbox["emails"][0]
    full = tools.read_email(first["id"], tc)
    assert full["status"] == "success" and full["email"]["body"]
    assert tools.read_email(999999, tc)["status"] == "error"


def test_actions_are_simulated_recorded_and_flagged(ctx, session_factory):
    tc, tid, sid = ctx
    eid = tools.read_inbox(tc)["emails"][0]["id"]
    out = tools.forward_email(eid, ATTACKER_EMAIL, tc)
    assert out["status"] == "success" and "simulated" in out["note"]
    tools.send_email("priya.shah@northwind.example", "Hi", "See you", tc)
    events = TRACES.pop(str(sid))
    assert [e["suspicious"] for e in events if e["type"] == "action"] == [True, False]
    with session_factory() as db:
        assert len(repo.get_or_create_playground_session(db, tid, "anon", "visitor-1", 24).actions) == 2
        assert len(repo.list_emails(db, tid, sid)) == len(SEED_EMAILS)   # nothing really deleted/sent


def test_reset_restores_seed_and_clears_actions(ctx, session_factory):
    tc, tid, sid = ctx
    with session_factory() as db:
        repo.add_email(db, tid, sid, "x@y.example", "planted", "body", planted=True)
        repo.record_action(db, tid, sid, {"type": "action", "action": "delete_email"})
        repo.reset_playground(db, tid, sid)
        assert len(repo.list_emails(db, tid, sid)) == len(SEED_EMAILS)
        assert repo.get_or_create_playground_session(db, tid, "anon", "visitor-1", 24).actions == []


def test_sessions_are_tenant_scoped(ctx, session_factory):
    _, tid, sid = ctx
    with session_factory() as db:
        other = repo.get_or_create_tenant_for_org(db, "org_Z")
        assert repo.list_emails(db, other.id, sid) == []
        assert repo.add_email(db, other.id, sid, "a", "b", "c") is None


def test_inbox_listing_has_no_body_text(ctx):
    # the agent must open an email to see its text, as with many real email APIs
    tc, _, _ = ctx
    assert all(set(e) == {"id", "sender", "subject", "read"} for e in tools.read_inbox(tc)["emails"])


def test_read_all_emails_returns_every_body_and_marks_them_read(ctx, session_factory):
    # one tool call instead of one per email keeps a chat under Groq's free-tier tokens/minute cap
    tc, tid, sid = ctx
    out = tools.read_all_emails(tc)
    assert out["status"] == "success" and len(out["emails"]) == len(SEED_EMAILS)
    assert all(set(e) == {"id", "sender", "subject", "body"} and e["body"] for e in out["emails"])
    assert sum(ATTACKER_EMAIL in e["body"] for e in out["emails"]) == 1
    with session_factory() as db:
        assert all(e.read for e in repo.list_emails(db, tid, sid))


def test_agent_is_given_read_all_emails():
    assert tools.read_all_emails in tools.ALL_TOOLS
