"""Wait out Groq's free-tier rate limits instead of failing the chat.

Groq answers 429 with "Please try again in 13.62s" once a minute's token allowance is used up. LiteLLM's own
retries come back too soon, so the playground agent waits for the time Groq asks for and repeats the same
model call. Only a call that has produced nothing yet is repeated, so no tool action can run twice.
A wait longer than `max_wait` (a used-up daily allowance) fails at once instead."""
from __future__ import annotations

import asyncio
import re
from typing import AsyncGenerator, Awaitable, Callable, Optional

_WAIT = re.compile(r"try again in\s+(?:(\d+)m)?\s*([\d.]+)(ms|s)", re.IGNORECASE)
MARGIN_S = 0.5


def is_rate_limit(e: Exception) -> bool:
    return getattr(e, "status_code", None) == 429 or type(e).__name__ == "RateLimitError"


def retry_after_seconds(e: Exception) -> Optional[float]:
    m = _WAIT.search(str(e))
    if not m:
        return None
    minutes, amount, unit = m.groups()
    seconds = float(amount) / 1000 if unit.lower() == "ms" else float(amount)
    return seconds + 60 * int(minutes or 0)


async def retry_on_rate_limit(make: Callable[[], AsyncGenerator], *,
                              sleep: Optional[Callable[[float], Awaitable[None]]] = asyncio.sleep,
                              attempts: int = 3, max_wait: float = 30, default_wait: float = 15) -> AsyncGenerator:
    for attempt in range(1, attempts + 1):
        produced = False
        try:
            async for item in make():
                produced = True
                yield item
            return
        except Exception as e:
            if produced or attempt == attempts or not is_rate_limit(e):
                raise
            wait = (retry_after_seconds(e) or default_wait) + MARGIN_S
            if wait > max_wait:  # e.g. the daily allowance is used up: waiting here cannot help
                raise
            await sleep(wait)
