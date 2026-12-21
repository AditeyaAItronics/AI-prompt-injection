from firewall.config import FailureConfig, Policy, ThresholdConfig
from firewall.types import Verdict
from server.db.models import TenantSettings


def policy_from_settings(s: TenantSettings) -> Policy:
    return Policy(thresholds=ThresholdConfig(low=s.low, high=s.high),
                  judge_enabled=s.judge_enabled,
                  failure=FailureConfig(on_classifier_error=Verdict(s.on_classifier_error),
                                        on_judge_error=Verdict(s.on_judge_error)))
