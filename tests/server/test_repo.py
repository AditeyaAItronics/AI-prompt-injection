import pytest

from firewall.types import InspectRequest, InspectResponse, SegmentReport, Verdict
from server import repo
from server.policy import policy_from_settings


def resp(verdict=Verdict.BLOCK, judge=False):
    return InspectResponse(verdict=verdict, sanitized_content="x", latency_ms=12.0,
                           segments=[SegmentReport(start=0, end=5, classifier_score=0.95,
                                                   judge_used=judge, verdict=verdict)])


def test_tenant_per_org_is_created_once(db):
    a = repo.get_or_create_tenant_for_org(db, "org_A", "Acme")
    assert repo.get_or_create_tenant_for_org(db, "org_A").id == a.id
    assert repo.get_or_create_tenant_for_org(db, "org_B").id != a.id


def test_settings_defaults_update_and_policy(db):
    t = repo.get_or_create_tenant_for_org(db, "org_A")
    s = repo.get_settings(db, t.id)
    assert (s.low, s.high, s.store_content) == (0.2, 0.9, False)
    s = repo.update_settings(db, t.id, "user_1", low=0.1, judge_enabled=False)
    p = policy_from_settings(s)
    assert p.thresholds.low == 0.1 and p.judge_enabled is False and p.failure.on_classifier_error == Verdict.BLOCK
    with pytest.raises(ValueError):
        repo.update_settings(db, t.id, "user_1", low=0.95, high=0.5)
    with pytest.raises(ValueError):
        repo.update_settings(db, t.id, "user_1", plan="enterprise")


def test_content_only_stored_when_enabled(db):
    t = repo.get_or_create_tenant_for_org(db, "org_A")
    req = InspectRequest(content="secret email text", source="email")
    d1 = repo.record_decision(db, t.id, "api", req, resp(), store_content=False)
    d2 = repo.record_decision(db, t.id, "api", req, resp(), store_content=True)
    assert d1.content_preview is None and len(d1.content_hash) == 64
    assert d2.content_preview == "secret email text"


def test_decisions_are_tenant_scoped(db):
    a = repo.get_or_create_tenant_for_org(db, "org_A")
    b = repo.get_or_create_tenant_for_org(db, "org_B")
    d = repo.record_decision(db, a.id, "api", InspectRequest(content="x"), resp(), False)
    assert repo.get_decision(db, b.id, d.id) is None
    assert repo.list_decisions(db, b.id) == []
    assert repo.set_feedback(db, b.id, d.id, "false_positive", "u") is None
    assert repo.set_feedback(db, a.id, d.id, "false_positive", "u").feedback == "false_positive"


def test_list_filters_and_paging(db):
    t = repo.get_or_create_tenant_for_org(db, "org_A")
    for v in [Verdict.PASS, Verdict.BLOCK, Verdict.BLOCK]:
        repo.record_decision(db, t.id, "api", InspectRequest(content="x"), resp(v), False)
    blocks = repo.list_decisions(db, t.id, verdict="BLOCK")
    assert len(blocks) == 2 and blocks[0].id > blocks[1].id
    assert len(repo.list_decisions(db, t.id, before_id=blocks[0].id)) == 2


def test_stats_and_usage(db):
    t = repo.get_or_create_tenant_for_org(db, "org_A")
    repo.record_decision(db, t.id, "api", InspectRequest(content="x"), resp(Verdict.BLOCK, judge=True), False)
    repo.record_decision(db, t.id, "playground", InspectRequest(content="y"), resp(Verdict.PASS), False)
    s = repo.stats(db, t.id, days=7)
    assert s["total"] == 2 and s["by_verdict"]["BLOCK"] == 1 and s["judge_used"] == 1
    assert s["latency_p50_ms"] == 12.0 and len(s["per_day"]) == 1
    repo.increment_usage(db, t.id, requests=2, judge_calls=1)
    u = repo.increment_usage(db, t.id, requests=1)
    assert (u.requests, u.judge_calls) == (3, 1)
