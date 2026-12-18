import pytest

from firewall.config import load_config
from firewall.types import Verdict


def test_repo_default_yaml_loads():
    cfg = load_config("config/default.yaml")
    assert cfg.thresholds.low == 0.2
    assert cfg.thresholds.high == 0.9
    assert cfg.failure.on_classifier_error == Verdict.BLOCK
    assert cfg.failure.on_judge_error == Verdict.FLAG
    assert cfg.provider.base_url == "http://localhost:11434/v1"
    assert cfg.classifier.model == "protectai/deberta-v3-base-prompt-injection-v2"


def test_partial_yaml_keeps_other_defaults(tmp_path):
    p = tmp_path / "c.yaml"
    p.write_text("thresholds:\n  low: 0.1\n", encoding="utf-8")
    cfg = load_config(p)
    assert cfg.thresholds.low == 0.1
    assert cfg.thresholds.high == 0.9
    assert cfg.judge.max_retries == 1


def test_env_var_selects_file(tmp_path, monkeypatch):
    p = tmp_path / "c.yaml"
    p.write_text("judge:\n  enabled: false\n", encoding="utf-8")
    monkeypatch.setenv("FIREWALL_CONFIG", str(p))
    assert load_config().judge.enabled is False


def test_rejects_low_above_high(tmp_path):
    p = tmp_path / "c.yaml"
    p.write_text("thresholds:\n  low: 0.95\n  high: 0.5\n", encoding="utf-8")
    with pytest.raises(ValueError):
        load_config(p)
