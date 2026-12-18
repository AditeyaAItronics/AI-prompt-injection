"""Test doubles. Used by unit tests so nothing needs a GPU or Ollama."""
from __future__ import annotations

from typing import Optional, Union

from firewall.llm.base import LLMError


class FakeLLMProvider:
    def __init__(self, responses: Optional[list[Union[str, Exception]]] = None,
                 model: str = "fake-llm", reachable: bool = True):
        self.responses = list(responses or [])
        self.calls: list[list[dict[str, str]]] = []
        self.model = model
        self.reachable = reachable

    def complete(self, messages, *, json_mode=False, timeout_s=60.0, max_tokens=512) -> str:
        self.calls.append(messages)
        if not self.responses:
            raise LLMError("FakeLLMProvider: no responses left")
        r = self.responses.pop(0)
        if isinstance(r, Exception):
            raise r
        return r

    def ping(self) -> bool:
        return self.reachable


class FakeClassifier:
    def __init__(self, rules: Optional[dict[str, float]] = None, default: float = 0.0,
                 fail: bool = False, model: str = "fake-classifier"):
        self.rules = {k.lower(): v for k, v in (rules or {}).items()}
        self.default = default
        self.fail = fail
        self.model = model
        self.calls: list[list[str]] = []

    def score(self, texts: list[str]) -> list[float]:
        self.calls.append(list(texts))
        if self.fail:
            raise RuntimeError("FakeClassifier: configured to fail")
        out = []
        for t in texts:
            hits = [v for k, v in self.rules.items() if k in t.lower()]
            out.append(max(hits) if hits else self.default)
        return out
