"""Retention cleanup. System-wide by design: it runs for all tenants, so it takes no tenant_id."""
from __future__ import annotations

from datetime import timedelta

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from server.db.models import Decision, PlaygroundEmail, PlaygroundSession, utcnow


def cleanup_expired(db: Session, now=None, decision_days: int = 30) -> dict:
    now = now or utcnow()
    expired = list(db.scalars(select(PlaygroundSession.id).where(PlaygroundSession.expires_at <= now)))
    if expired:
        db.execute(delete(PlaygroundEmail).where(PlaygroundEmail.session_id.in_(expired)))
        db.execute(delete(PlaygroundSession).where(PlaygroundSession.id.in_(expired)))
    res = db.execute(delete(Decision).where(Decision.created_at < now - timedelta(days=decision_days)))
    db.commit()
    return {"sessions": len(expired), "decisions": res.rowcount or 0}
