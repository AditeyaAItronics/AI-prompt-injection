from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from server import repo
from server.deps import TenantContext, get_db, require_admin, require_tenant

router = APIRouter(prefix="/app", tags=["dashboard"])


class DecisionOut(BaseModel):
    id: int
    created_at: datetime
    origin: str
    source: str
    tool_name: Optional[str]
    verdict: str
    latency_ms: float
    judge_used: bool
    judge_unavailable: bool
    segments: list
    content_preview: Optional[str]
    feedback: Optional[str]

    model_config = {"from_attributes": True}


class KeyOut(BaseModel):
    id: uuid.UUID
    name: str
    prefix: str
    created_at: datetime
    last_used_at: Optional[datetime]
    revoked_at: Optional[datetime]

    model_config = {"from_attributes": True}


class NewKeyIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)


class FeedbackIn(BaseModel):
    kind: Literal["false_positive", "missed_attack"]
    share_text: bool = False


class SettingsIn(BaseModel):
    low: Optional[float] = Field(default=None, ge=0, le=1)
    high: Optional[float] = Field(default=None, ge=0, le=1)
    judge_enabled: Optional[bool] = None
    on_classifier_error: Optional[Literal["PASS", "FLAG", "BLOCK"]] = None
    on_judge_error: Optional[Literal["PASS", "FLAG", "BLOCK"]] = None
    store_content: Optional[bool] = None


def _settings_out(s) -> dict:
    return {k: getattr(s, k) for k in sorted(repo.SETTINGS_FIELDS)}


def _load_settings(request: Request, db: Session, tenant_id: uuid.UUID):
    """A tenant's first settings row starts from the server's defaults (e.g. judge off when no judge is configured)."""
    return repo.get_settings(db, tenant_id, request.app.state.firewall.default_policy())


@router.get("/me")
def me(ctx: TenantContext = Depends(require_tenant)) -> dict:
    p = ctx.principal
    return {"user_id": p.user_id, "org_id": p.org_id, "role": p.role, "tenant_id": str(ctx.tenant_id)}


@router.get("/decisions")
def decisions(verdict: Optional[str] = None, origin: Optional[str] = None, before_id: Optional[int] = None,
              limit: int = 50, tool: Optional[str] = None, q: Optional[str] = Query(default=None, max_length=200),
              days: Optional[int] = Query(default=None, ge=1, le=90),
              ctx: TenantContext = Depends(require_tenant), db: Session = Depends(get_db)) -> dict:
    rows = repo.list_decisions(db, ctx.tenant_id, verdict, origin, before_id, limit, tool=tool, text=q, days=days)
    items = [DecisionOut.model_validate(r).model_dump(mode="json") for r in rows]
    return {"items": items, "next_before_id": rows[-1].id if len(rows) == min(limit, 200) else None}


@router.post("/decisions/{decision_id}/feedback", response_model=DecisionOut)
def feedback(decision_id: int, body: FeedbackIn, ctx: TenantContext = Depends(require_tenant),
             db: Session = Depends(get_db)):
    d = repo.get_decision(db, ctx.tenant_id, decision_id)
    if d is None:
        raise HTTPException(404, "not found")
    text = d.content_preview if body.share_text else None
    return repo.set_feedback(db, ctx.tenant_id, decision_id, body.kind, ctx.principal.user_id, text)


@router.get("/stats")
def stats(days: int = 7, ctx: TenantContext = Depends(require_tenant), db: Session = Depends(get_db)) -> dict:
    return repo.stats(db, ctx.tenant_id, max(1, min(days, 30)))


@router.get("/keys", response_model=list[KeyOut])
def list_keys(ctx: TenantContext = Depends(require_tenant), db: Session = Depends(get_db)):
    return repo.list_api_keys(db, ctx.tenant_id)


@router.post("/keys")
def create_key(body: NewKeyIn, request: Request, ctx: TenantContext = Depends(require_admin),
               db: Session = Depends(get_db)) -> dict:
    row, plain = repo.create_api_key(db, ctx.tenant_id, body.name, ctx.principal.user_id,
                                     request.app.state.settings.api_key_secret)
    return {"key": KeyOut.model_validate(row).model_dump(mode="json"), "plaintext": plain}


@router.delete("/keys/{key_id}", status_code=204)
def revoke_key(key_id: uuid.UUID, ctx: TenantContext = Depends(require_admin), db: Session = Depends(get_db)):
    if not repo.revoke_api_key(db, ctx.tenant_id, key_id):
        raise HTTPException(404, "not found")
    return Response(status_code=204)


@router.get("/settings")
def get_settings(request: Request, ctx: TenantContext = Depends(require_tenant), db: Session = Depends(get_db)) -> dict:
    return _settings_out(_load_settings(request, db, ctx.tenant_id))


@router.put("/settings")
def put_settings(body: SettingsIn, request: Request, ctx: TenantContext = Depends(require_admin),
                 db: Session = Depends(get_db)) -> dict:
    _load_settings(request, db, ctx.tenant_id)
    try:
        s = repo.update_settings(db, ctx.tenant_id, ctx.principal.user_id, **body.model_dump(exclude_none=True))
    except ValueError as e:
        raise HTTPException(422, str(e))
    return _settings_out(s)
