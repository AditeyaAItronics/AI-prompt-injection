"""Per-tenant daily usage counters."""
from __future__ import annotations

import uuid
from datetime import date
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from server.db.models import Usage, utcnow


def get_usage(db: Session, tenant_id: uuid.UUID, day: Optional[date] = None) -> Optional[Usage]:
    day = day or utcnow().date()
    return db.scalar(select(Usage).where(Usage.tenant_id == tenant_id, Usage.day == day))


def increment_usage(db: Session, tenant_id: uuid.UUID, requests: int = 0, judge_calls: int = 0,
                    agent_calls: int = 0) -> Usage:
    u = get_usage(db, tenant_id)
    if u is None:
        u = Usage(tenant_id=tenant_id, day=utcnow().date(), requests=0, judge_calls=0, agent_calls=0)
        db.add(u)
    u.requests += requests
    u.judge_calls += judge_calls
    u.agent_calls += agent_calls
    db.commit()
    return u
