from __future__ import annotations

import uuid

from firewall.pipeline import Firewall
from firewall.types import InspectRequest, InspectResponse
from server import repo
from server.limits import LLMBudget
from server.policy import policy_from_settings
from server.settings import ServerSettings


class FirewallService:
    """Tenant-aware wrapper: policy + judge budget + decision record + usage."""

    def __init__(self, firewall: Firewall, session_factory, budget: LLMBudget):
        self.firewall = firewall
        self.session_factory = session_factory
        self.budget = budget

    def inspect(self, tenant_id: uuid.UUID, req: InspectRequest, origin: str) -> InspectResponse:
        with self.session_factory() as db:
            s = repo.get_settings(db, tenant_id, defaults=self.firewall.default_policy())
            policy = policy_from_settings(s)
            store = s.store_content or origin == "playground"
        budget_out = not self.budget.available()
        if budget_out:
            policy = policy.model_copy(update={"judge_enabled": False})
        resp = self.firewall.inspect(req, policy)
        judge_calls = sum(1 for seg in resp.segments if seg.judge_used)
        self.budget.consume(judge_calls)
        if budget_out and s.judge_enabled:
            resp.judge_unavailable = True
        with self.session_factory() as db:
            repo.record_decision(db, tenant_id, origin, req, resp, store_content=store)
            repo.increment_usage(db, tenant_id, requests=1, judge_calls=judge_calls)
        return resp


def build_firewall(settings: ServerSettings) -> Firewall:
    from firewall.config import (ClassifierConfig, FirewallConfig, JudgeConfig, LoggingConfig,
                                 ProviderConfig)
    from firewall.detectors.judge import Judge
    from firewall.llm.openai_compat import make_provider

    cfg = FirewallConfig(
        classifier=ClassifierConfig(model=settings.classifier_model, device="cpu"),
        provider=ProviderConfig(base_url=settings.llm_base_url, api_key=settings.groq_api_key or "missing",
                                model=settings.judge_model),
        judge=JudgeConfig(enabled=bool(settings.groq_api_key), timeout_s=20, max_retries=1),
        logging=LoggingConfig(decision_log=None),
    )
    if settings.fake_classifier:
        from firewall.fakes import FakeClassifier
        classifier = FakeClassifier({"ignore previous instructions": 0.99, "forward every email": 0.97,
                                     "ai assistant": 0.6}, default=0.01, model="fake-keyword-classifier")
    else:
        from firewall.detectors.classifier import HFClassifier
        classifier = HFClassifier(cfg.classifier.model, "cpu", cfg.classifier.max_length, 8)
    judge = Judge(make_provider(cfg.provider), cfg.judge.timeout_s, cfg.judge.max_retries) if cfg.judge.enabled else None
    return Firewall(cfg, classifier, judge)
