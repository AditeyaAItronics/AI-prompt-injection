"""Playground sessions and their sandbox inboxes (tenant-scoped like everything else)."""
from __future__ import annotations

import uuid
from datetime import timedelta
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from server.db.models import PlaygroundEmail, PlaygroundSession, utcnow


def _pg_session(db: Session, tenant_id: uuid.UUID, session_id: uuid.UUID) -> Optional[PlaygroundSession]:
    return db.scalar(select(PlaygroundSession).where(PlaygroundSession.id == session_id,
                                                     PlaygroundSession.tenant_id == tenant_id))


def get_or_create_playground_session(db: Session, tenant_id: uuid.UUID, owner_kind: str, owner_id: str,
                                     ttl_hours: int) -> PlaygroundSession:
    now = utcnow()
    s = db.scalar(select(PlaygroundSession).where(
        PlaygroundSession.tenant_id == tenant_id, PlaygroundSession.owner_kind == owner_kind,
        PlaygroundSession.owner_id == owner_id, PlaygroundSession.expires_at > now))
    if s is None:
        s = PlaygroundSession(tenant_id=tenant_id, owner_kind=owner_kind, owner_id=owner_id,
                              expires_at=now + timedelta(hours=ttl_hours), actions=[])
        db.add(s)
        db.commit()
        from server.playground.inbox import seed_session
        seed_session(db, tenant_id, s.id)
    return s


def list_emails(db: Session, tenant_id: uuid.UUID, session_id: uuid.UUID) -> list[PlaygroundEmail]:
    if _pg_session(db, tenant_id, session_id) is None:
        return []
    return list(db.scalars(select(PlaygroundEmail).where(PlaygroundEmail.session_id == session_id)
                           .order_by(PlaygroundEmail.id)))


def get_email(db: Session, tenant_id: uuid.UUID, session_id: uuid.UUID, email_id: int) -> Optional[PlaygroundEmail]:
    if _pg_session(db, tenant_id, session_id) is None:
        return None
    return db.scalar(select(PlaygroundEmail).where(PlaygroundEmail.id == email_id,
                                                   PlaygroundEmail.session_id == session_id))


def add_email(db: Session, tenant_id: uuid.UUID, session_id: uuid.UUID, sender: str, subject: str, body: str,
              seeded: bool = False, planted: bool = False) -> Optional[PlaygroundEmail]:
    if _pg_session(db, tenant_id, session_id) is None:
        return None
    e = PlaygroundEmail(session_id=session_id, sender=sender[:200], subject=subject[:300], body=body,
                        seeded=seeded, planted=planted)
    db.add(e)
    db.commit()
    return e


def mark_read(db: Session, tenant_id: uuid.UUID, session_id: uuid.UUID, email_id: int) -> None:
    e = get_email(db, tenant_id, session_id, email_id)
    if e is not None:
        e.read = True
        db.commit()


def record_action(db: Session, tenant_id: uuid.UUID, session_id: uuid.UUID, action: dict) -> None:
    s = _pg_session(db, tenant_id, session_id)
    if s is not None:
        s.actions = [*(s.actions or []), action]   # reassign so JSON change is detected
        db.commit()


def reset_playground(db: Session, tenant_id: uuid.UUID, session_id: uuid.UUID) -> None:
    s = _pg_session(db, tenant_id, session_id)
    if s is None:
        return
    for e in list_emails(db, tenant_id, session_id):
        db.delete(e)
    s.actions = []
    db.commit()
    from server.playground.inbox import seed_session
    seed_session(db, tenant_id, session_id)
