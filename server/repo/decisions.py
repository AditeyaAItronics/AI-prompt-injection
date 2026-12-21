"""Firewall decisions: recording, listing, feedback and dashboard stats."""
from __future__ import annotations

import hashlib
import uuid
from collections import Counter, defaultdict
from datetime import timedelta
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from firewall.metrics import latency_stats
from firewall.types import InspectRequest, InspectResponse
from server.db.models import Decision, utcnow

FEEDBACK_KINDS = {"false_positive", "missed_attack"}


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
                   origin: Optional[str] = None, before_id: Optional[int] = None, limit: int = 50,
                   tool: Optional[str] = None, text: Optional[str] = None, days: Optional[int] = None) -> list[Decision]:
    """Newest first. `text` searches the stored preview (case-insensitive); `days` keeps the last N days."""
    q = select(Decision).where(Decision.tenant_id == tenant_id)
    if tool:
        q = q.where(Decision.tool_name == tool)
    if text:
        literal = text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")  # search the text as typed
        q = q.where(Decision.content_preview.ilike(f"%{literal}%", escape="\\"))
    if days:
        q = q.where(Decision.created_at >= utcnow() - timedelta(days=days))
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
