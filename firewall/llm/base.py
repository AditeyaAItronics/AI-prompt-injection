from __future__ import annotations

from typing import Protocol


class LLMError(Exception):
    """Any failure talking to an LLM: network, timeout, HTTP error, empty reply."""


class LLMProvider(Protocol):
    model: str

    def complete(self, messages: list[dict[str, str]], *, json_mode: bool = False,
                 timeout_s: float = 60.0, max_tokens: int = 512) -> str: ...

    def ping(self) -> bool: ...
