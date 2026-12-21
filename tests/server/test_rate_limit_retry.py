import asyncio

import pytest

from server.playground.ratelimit import retry_after_seconds, retry_on_rate_limit


class RateLimitError(Exception):
    status_code = 429


def run(agen):
    async def collect():
        return [x async for x in agen]
    return asyncio.run(collect())


@pytest.mark.parametrize("msg,expected", [
    ("Rate limit reached ... Please try again in 13.62s. Need more tokens?", 13.62),
    ("Please try again in 1m2.5s.", 62.5),
    ("Please try again in 450ms.", 0.45),
    ("no hint here", None),
])
def test_reads_the_wait_from_groqs_message(msg, expected):
    got = retry_after_seconds(RateLimitError(msg))
    assert got == pytest.approx(expected) if expected is not None else got is None


def test_waits_as_asked_and_retries_the_same_call():
    calls, slept = [], []

    async def sleep(s):
        slept.append(s)

    def make():
        async def gen():
            calls.append(1)
            if len(calls) == 1:
                raise RateLimitError("Please try again in 4.5s.")
            yield "answer"
        return gen()

    assert run(retry_on_rate_limit(make, sleep=sleep)) == ["answer"]
    assert len(calls) == 2 and slept == [pytest.approx(5.0)]  # a little margin on top of Groq's hint


def test_gives_up_after_the_last_attempt():
    slept = []

    async def sleep(s):
        slept.append(s)

    def make():
        async def gen():
            raise RateLimitError("Please try again in 2s.")
            yield  # pragma: no cover
        return gen()

    with pytest.raises(RateLimitError):
        run(retry_on_rate_limit(make, sleep=sleep, attempts=3))
    assert slept == [2.5, 2.5]


def test_does_not_wait_when_groq_asks_for_longer_than_max_wait():
    """A used-up daily allowance says e.g. "try again in 14m24s": waiting cannot help, so fail at once."""
    def make():
        async def gen():
            raise RateLimitError("Limit 100, Used 100. Please try again in 14m24s.")
            yield  # pragma: no cover
        return gen()

    with pytest.raises(RateLimitError):
        run(retry_on_rate_limit(make, sleep=None, max_wait=30))


def test_other_errors_and_errors_after_output_are_not_retried():
    def boom():
        async def gen():
            raise ValueError("bad")
            yield  # pragma: no cover
        return gen()

    with pytest.raises(ValueError):
        run(retry_on_rate_limit(boom, sleep=None))

    n = []

    def late():
        async def gen():
            n.append(1)
            yield "part"
            raise RateLimitError("Please try again in 1s.")
        return gen()

    with pytest.raises(RateLimitError):
        run(retry_on_rate_limit(late, sleep=None))
    assert n == [1]
