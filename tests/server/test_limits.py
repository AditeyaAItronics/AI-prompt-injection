from datetime import datetime

from server.limits import LLMBudget, RateLimiter, seconds_until_utc_midnight


def test_rate_limiter_sliding_minute():
    rl = RateLimiter()
    assert rl.hit("t1", 2, now=100.0) == (True, 0)
    assert rl.hit("t1", 2, now=110.0) == (True, 0)
    ok, retry = rl.hit("t1", 2, now=120.0)
    assert ok is False and 1 <= retry <= 60
    assert rl.hit("t2", 2, now=120.0)[0] is True       # other key unaffected
    assert rl.hit("t1", 2, now=161.0)[0] is True       # first hit aged out


def test_budget_consume_and_daily_reset():
    b = LLMBudget(3)
    b.consume(2)
    assert b.available() and b.remaining() == 1
    b.consume(1)
    assert not b.available()
    b._day = "1999-01-01"                               # simulate a new day
    assert b.available() and b.remaining() == 3


def test_seconds_until_midnight():
    assert seconds_until_utc_midnight(datetime(2026, 1, 1, 23, 59, 0)) == 60
