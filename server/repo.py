"""The ONLY data-access layer. Every function touching tenant data takes tenant_id."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from server.db.models import Tenant


def get_demo_tenant(db: Session) -> Tenant:
    t = db.scalar(select(Tenant).where(Tenant.is_demo.is_(True)))
    if t is None:
        t = Tenant(name="Public demo", is_demo=True)
        db.add(t)
        db.commit()
    return t
