"""In-process limits. One API instance on Railway, so in-memory state is enough."""
from __future__ import annotations

import threading
import time
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from typing import Optional


class RateLimiter:
    def __init__(self):
        self._hits: dict[str, deque] = defaultdict(deque)
        self._lock = threading.Lock()

    def hit(self, key: str, per_minute: int, now: Optional[float] = None) -> tuple[bool, int]:
        now = time.time() if now is None else now
        if per_minute <= 0:
            return False, 60
        with self._lock:
            q = self._hits[key]
            while q and q[0] <= now - 60:
                q.popleft()
            if len(q) >= per_minute:
                return False, max(1, int(q[0] + 60 - now) + 1)
            q.append(now)
            return True, 0


def _today() -> str:
    return datetime.now(timezone.utc).date().isoformat()


class LLMBudget:
    """Daily cap on calls to one Groq model, across all tenants (one instance for the judge, one for the agent)."""

    def __init__(self, daily_limit: int):
        self.daily_limit = daily_limit
        self._day = _today()
        self._used = 0
        self._lock = threading.Lock()

    def _roll(self) -> None:
        if self._day != _today():
            self._day, self._used = _today(), 0

    def available(self) -> bool:
        with self._lock:
            self._roll()
            return self._used < self.daily_limit

    def remaining(self) -> int:
        with self._lock:
            self._roll()
            return max(0, self.daily_limit - self._used)

    def consume(self, n: int) -> None:
        with self._lock:
            self._roll()
            self._used += max(0, n)


def seconds_until_utc_midnight(now: Optional[datetime] = None) -> int:
    now = now or datetime.now(timezone.utc).replace(tzinfo=None)
    tomorrow = (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    return int((tomorrow - now).total_seconds())
