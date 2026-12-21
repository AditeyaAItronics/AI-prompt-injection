"""Background retention cleanup, started by the app's lifespan when cleanup_interval_s > 0."""
from __future__ import annotations

import asyncio
import logging

from server import repo

log = logging.getLogger("cleanup")


def run_once(session_factory) -> dict:
    with session_factory() as db:
        return repo.cleanup_expired(db)


async def loop(session_factory, interval_s: int) -> None:
    while True:
        try:
            log.info("cleanup: %s", await asyncio.to_thread(run_once, session_factory))
        except Exception:
            log.exception("cleanup failed")
        await asyncio.sleep(interval_s)
