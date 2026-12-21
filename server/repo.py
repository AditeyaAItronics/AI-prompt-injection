"""The ONLY data-access layer. Every function touching tenant data takes tenant_id.
Exception: find_tenant_id_for_key (it looks a tenant UP from an API key)."""
from __future__ import annotations

import hashlib
import uuid
from collections import Counter, defaultdict
from datetime import date, timedelta
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from firewall.config import Policy
from firewall.metrics import latency_stats
from firewall.types import InspectRequest, InspectResponse, Verdict
from server.auth.api_keys import PREFIX, generate_key, hash_key, key_prefix, matches
from server.db.models import ApiKey, Decision, Tenant, TenantSettings, Usage, utcnow

SETTINGS_FIELDS = {"low", "high", "judge_enabled", "on_classifier_error", "on_judge_error", "store_content"}
FEEDBACK_KINDS = {"false_positive", "missed_attack"}


# ---------- tenants ----------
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


# ---------- settings ----------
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


# ---------- decisions ----------
def record_decision(db: Session, tenant_id: uuid.UUID, origin: str, req: InspectRequest,
                    resp: InspectResponse, store_content: bool) -> Decision:
    d = Decision(
        tenant_id=tenant_id, origin=origin, source=req.source, tool_name=req.tool_name,
        verdict=resp.verdict.value, latency_ms=resp.latency_ms,
        judge_used=any(s.judge_used for s in resp.segments), judge_unavailable=resp.judge_unavailable,
        segments=[s.model_dump(mode="json") for s in resp.segments],
        content_hash=hashlib.sha256(req.content.encode("utf-8")).hexdigest(),
        content_preview=req.content[:500] if store_content else None,
    )
    db.add(d)
    db.commit()
    return d


def list_decisions(db: Session, tenant_id: uuid.UUID, verdict: Optional[str] = None,
                   origin: Optional[str] = None, before_id: Optional[int] = None, limit: int = 50) -> list[Decision]:
    q = select(Decision).where(Decision.tenant_id == tenant_id)
    if verdict:
        q = q.where(Decision.verdict == verdict)
    if origin:
        q = q.where(Decision.origin == origin)
    if before_id:
        q = q.where(Decision.id < before_id)
    return list(db.scalars(q.order_by(Decision.id.desc()).limit(min(limit, 200))))


def get_decision(db: Session, tenant_id: uuid.UUID, decision_id: int) -> Optional[Decision]:
    return db.scalar(select(Decision).where(Decision.id == decision_id, Decision.tenant_id == tenant_id))


def set_feedback(db: Session, tenant_id: uuid.UUID, decision_id: int, kind: str, user_id: str,
                 text: Optional[str] = None) -> Optional[Decision]:
    if kind not in FEEDBACK_KINDS:
        raise ValueError(f"feedback must be one of {sorted(FEEDBACK_KINDS)}")
    d = get_decision(db, tenant_id, decision_id)
    if d is None:
        return None
    d.feedback, d.feedback_text, d.feedback_by, d.feedback_at = kind, text, user_id, utcnow()
    db.commit()
    return d


def stats(db: Session, tenant_id: uuid.UUID, days: int = 7) -> dict:
    since = utcnow() - timedelta(days=days)
    rows = list(db.scalars(select(Decision).where(Decision.tenant_id == tenant_id, Decision.created_at >= since)))
    per_day: dict[str, Counter] = defaultdict(Counter)
    for r in rows:
        per_day[r.created_at.date().isoformat()][r.verdict] += 1
    lat = latency_stats([r.latency_ms for r in rows])
    return {
        "days": days,
        "total": len(rows),
        "by_verdict": dict(Counter(r.verdict for r in rows)),
        "per_day": [{"day": d, **dict(c)} for d, c in sorted(per_day.items())],
        "judge_used": sum(r.judge_used for r in rows),
        "judge_unavailable": sum(r.judge_unavailable for r in rows),
        "latency_p50_ms": lat["median_ms"],
        "latency_p95_ms": lat["p95_ms"],
    }


# ---------- usage ----------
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


# ---------- API keys ----------
def create_api_key(db: Session, tenant_id: uuid.UUID, name: str, created_by: str, secret: str) -> tuple[ApiKey, str]:
    plain = generate_key()
    row = ApiKey(tenant_id=tenant_id, name=name[:100] or "key", prefix=key_prefix(plain),
                 key_hash=hash_key(plain, secret), created_by=created_by)
    db.add(row)
    db.commit()
    return row, plain


def list_api_keys(db: Session, tenant_id: uuid.UUID) -> list[ApiKey]:
    return list(db.scalars(select(ApiKey).where(ApiKey.tenant_id == tenant_id).order_by(ApiKey.created_at.desc())))


def revoke_api_key(db: Session, tenant_id: uuid.UUID, key_id: uuid.UUID) -> bool:
    row = db.scalar(select(ApiKey).where(ApiKey.id == key_id, ApiKey.tenant_id == tenant_id))
    if row is None:
        return False
    row.revoked_at = row.revoked_at or utcnow()
    db.commit()
    return True


def find_tenant_id_for_key(db: Session, plaintext: str, secret: str) -> Optional[uuid.UUID]:
    if not plaintext.startswith(PREFIX):
        return None
    row = db.scalar(select(ApiKey).where(ApiKey.prefix == key_prefix(plaintext)))
    if row is None or row.revoked_at is not None or not matches(plaintext, row.key_hash, secret):
        return None
    row.last_used_at = utcnow()
    db.commit()
    return row.tenant_id
