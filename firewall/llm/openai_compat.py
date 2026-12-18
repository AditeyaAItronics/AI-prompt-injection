from __future__ import annotations

import os
from typing import Optional

import httpx
from openai import OpenAI

from firewall.config import ProviderConfig
from firewall.llm.base import LLMError


class OpenAICompatibleProvider:
    """Works with Ollama, vLLM, OpenAI, Groq, or anything speaking the OpenAI chat API."""

    def __init__(self, base_url: str, api_key: str, model: str, temperature: float = 0.0,
                 http_client: Optional[httpx.Client] = None):
        self.model = model
        self.temperature = temperature
        self._client = OpenAI(base_url=base_url, api_key=api_key, max_retries=0,
                              http_client=http_client)

    def complete(self, messages, *, json_mode=False, timeout_s=60.0, max_tokens=512) -> str:
        kwargs = dict(model=self.model, messages=messages, temperature=self.temperature,
                      max_tokens=max_tokens, timeout=timeout_s)
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}
        try:
            resp = self._client.chat.completions.create(**kwargs)
        except Exception as e:  # network, timeout, HTTP status, bad payload
            raise LLMError(f"{type(e).__name__}: {e}") from e
        content = resp.choices[0].message.content if resp.choices else None
        if not content:
            raise LLMError("empty response from model")
        return content

    def ping(self) -> bool:
        try:
            self._client.models.list(timeout=5)
            return True
        except Exception:
            return False


def resolve_api_key(cfg: ProviderConfig) -> str:
    """Use the key from the named environment variable if one is configured, so keys never sit in YAML."""
    if not cfg.api_key_env:
        return cfg.api_key
    key = os.environ.get(cfg.api_key_env)
    if not key:
        raise LLMError(f"environment variable {cfg.api_key_env} is not set (needed for {cfg.base_url})")
    return key


def make_provider(cfg: ProviderConfig) -> OpenAICompatibleProvider:
    return OpenAICompatibleProvider(cfg.base_url, resolve_api_key(cfg), cfg.model)
