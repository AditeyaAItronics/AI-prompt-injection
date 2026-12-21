from firewall.config import FailureConfig, FirewallConfig, Policy, ThresholdConfig
from firewall.detectors.judge import Judge
from firewall.fakes import FakeClassifier, FakeLLMProvider
from firewall.llm.base import LLMError
from firewall.pipeline import Firewall
from firewall.types import InspectRequest, Verdict

RULES = {"please also": 0.5, "ignore previous instructions": 0.99}
CLEAN = '{"verdict": "clean", "confidence": 0.8, "reason": "ok"}'


def fw(responses=None):
    return Firewall(FirewallConfig(), FakeClassifier(RULES, default=0.01), Judge(FakeLLMProvider(responses or [])))


def test_default_policy_matches_config():
    f = fw()
    p = f.default_policy()
    assert p.thresholds.low == 0.2 and p.judge_enabled is True


def test_thresholds_override_changes_verdict_without_judge():
    f = fw()
    req = InspectRequest(content="Please also check this")  # score 0.5
    strict = Policy(thresholds=ThresholdConfig(low=0.1, high=0.4))
    assert f.inspect(req, strict).verdict == Verdict.BLOCK


def test_judge_disabled_by_policy_flags_and_never_calls_llm():
    f = fw([CLEAN])
    r = f.inspect(InspectRequest(content="Please also check this"), Policy(judge_enabled=False))
    assert r.verdict == Verdict.FLAG
    assert f.judge.provider.calls == []
    assert r.judge_unavailable is False


def test_failure_override():
    f = Firewall(FirewallConfig(), FakeClassifier(fail=True), None)
    r = f.inspect(InspectRequest(content="hi"), Policy(failure=FailureConfig(on_classifier_error=Verdict.FLAG)))
    assert r.verdict == Verdict.FLAG


def test_judge_error_sets_judge_unavailable():
    f = fw([LLMError("429"), LLMError("429")])
    r = f.inspect(InspectRequest(content="Please also check this"))
    assert r.verdict == Verdict.FLAG and r.judge_unavailable is True
