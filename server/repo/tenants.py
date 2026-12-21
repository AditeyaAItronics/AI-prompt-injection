"""Tenants and their firewall settings."""
from __future__ import annotations

import uuid
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from firewall.config import Policy
from firewall.types import Verdict
from server.db.models import Tenant, TenantSettings, utcnow

SETTINGS_FIELDS = {"low", "high", "judge_enabled", "on_classifier_error", "on_judge_error", "store_content"}


def get_demo_tenant(db: Session) -> Tenant:
    t = db.scalar(select(Tenant).where(Tenant.is_demo.is_(True)))
    if t is None:
        t = Tenant(name="Public demo", is_demo=True)
        db.add(t)
        db.commit()
    return t


def get_or_create_tenant_for_org(db: Session, clerk_org_id: str, name: str = "") -> Tenant:
    t = db.scalar(select(Tenant).where(Tenant.clerk_org_id == clerk_org_id))
    if t is None:
        t = Tenant(clerk_org_id=clerk_org_id, name=name)
        db.add(t)
        db.commit()
    return t


def get_settings(db: Session, tenant_id: uuid.UUID, defaults: Optional[Policy] = None) -> TenantSettings:
    s = db.get(TenantSettings, tenant_id)
    if s is None:
        s = TenantSettings(tenant_id=tenant_id)
        if defaults is not None:
            s.low, s.high = defaults.thresholds.low, defaults.thresholds.high
            s.judge_enabled = defaults.judge_enabled
            s.on_classifier_error = defaults.failure.on_classifier_error.value
            s.on_judge_error = defaults.failure.on_judge_error.value
        db.add(s)
        db.commit()
    return s


def update_settings(db: Session, tenant_id: uuid.UUID, updated_by: str, **fields) -> TenantSettings:
    unknown = set(fields) - SETTINGS_FIELDS
    if unknown:
        raise ValueError(f"unknown settings: {sorted(unknown)}")
    s = get_settings(db, tenant_id)
    low = fields.get("low", s.low)
    high = fields.get("high", s.high)
    if not (0.0 <= low <= high <= 1.0):
        raise ValueError("need 0 <= low <= high <= 1")
    for key in ("on_classifier_error", "on_judge_error"):
        if key in fields:
            fields[key] = Verdict(fields[key]).value
    for k, v in fields.items():
        setattr(s, k, v)
    s.updated_by, s.updated_at = updated_by, utcnow()
    db.commit()
    return s
