from __future__ import annotations

import os
from pathlib import Path
from typing import Optional, Union

import yaml
from pydantic import BaseModel, Field, model_validator

from firewall.types import Verdict

DEFAULT_CONFIG_PATH = Path("config/default.yaml")


class ThresholdConfig(BaseModel):
    low: float = 0.2
    high: float = 0.9

    @model_validator(mode="after")
    def _ordered(self) -> "ThresholdConfig":
        if not (0.0 <= self.low <= self.high <= 1.0):
            raise ValueError(f"need 0 <= low <= high <= 1, got low={self.low} high={self.high}")
        return self


class ClassifierConfig(BaseModel):
    model: str = "protectai/deberta-v3-base-prompt-injection-v2"
    device: str = "auto"
    max_length: int = 512
    batch_size: int = 16


class ProviderConfig(BaseModel):
    base_url: str = "http://localhost:11434/v1"
    api_key: str = "ollama"
    api_key_env: Optional[str] = None  # if set, read the key from this environment variable instead
    model: str = "qwen2.5:3b"


class JudgeConfig(BaseModel):
    enabled: bool = True
    timeout_s: float = 60.0
    max_retries: int = 1


class SegmentConfig(BaseModel):
    max_words: int = 300
    max_segments: int = 64


class FailureConfig(BaseModel):
    on_classifier_error: Verdict = Verdict.BLOCK
    on_judge_error: Verdict = Verdict.FLAG


class LoggingConfig(BaseModel):
    decision_log: Optional[str] = "logs/decisions.jsonl"


class FirewallConfig(BaseModel):
    thresholds: ThresholdConfig = Field(default_factory=ThresholdConfig)
    classifier: ClassifierConfig = Field(default_factory=ClassifierConfig)
    provider: ProviderConfig = Field(default_factory=ProviderConfig)
    judge: JudgeConfig = Field(default_factory=JudgeConfig)
    segment: SegmentConfig = Field(default_factory=SegmentConfig)
    failure: FailureConfig = Field(default_factory=FailureConfig)
    logging: LoggingConfig = Field(default_factory=LoggingConfig)


def load_config(path: Union[str, Path, None] = None) -> FirewallConfig:
    """Load YAML config. Order: explicit path, $FIREWALL_CONFIG, config/default.yaml."""
    if path is None:
        path = os.environ.get("FIREWALL_CONFIG", str(DEFAULT_CONFIG_PATH))
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    return FirewallConfig.model_validate(data)


class Policy(BaseModel):
    """Per-call settings. The server builds one from each tenant's settings."""
    thresholds: ThresholdConfig = Field(default_factory=ThresholdConfig)
    judge_enabled: bool = True
    failure: FailureConfig = Field(default_factory=FailureConfig)
