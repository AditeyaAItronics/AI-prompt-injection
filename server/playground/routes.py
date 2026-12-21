from __future__ import annotations

import asyncio
import uuid
from collections import defaultdict
from dataclasses import dataclass
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from server import repo
from server.auth.clerk import Principal
from server.deps import optional_principal
from server.limits import seconds_until_utc_midnight

router = APIRouter(prefix="/playground", tags=["playground"])
_LOCKS: dict[str, asyncio.Lock] = defaultdict(asyncio.Lock)


class ChatIn(BaseModel):
    message: str = Field(min_length=1)
    firewall: Literal["on", "off"] = "on"


class EmailIn(BaseModel):
    sender: str = Field(min_length=1, max_length=200)
    subject: str = Field(min_length=1, max_length=300)
    body: str = Field(min_length=1)


@dataclass
class Owner:
    tenant_id: uuid.UUID
    kind: str
    owner_id: str
    ttl_hours: int
    rate_key: str


def resolve_owner(request: Request, principal: Optional[Principal] = Depends(optional_principal)) -> Owner:
    with request.app.state.session_factory() as db:
        if principal and principal.org_id:
            t = repo.get_or_create_tenant_for_org(db, principal.org_id)
            return Owner(t.id, "user", principal.user_id, 168, f"tenant:{t.id}")
        visitor = request.headers.get("x-demo-visitor", "")
        try:
            visitor = str(uuid.UUID(visitor))
        except ValueError:
            raise HTTPException(400, "X-Demo-Visitor header (a UUID) is required")
        ip = request.client.host if request.client else "unknown"
        return Owner(repo.get_demo_tenant(db).id, "anon", visitor, 24, f"visitor:{visitor}:{ip}")


def _session(request: Request, owner: Owner):
    with request.app.state.session_factory() as db:
        return repo.get_or_create_playground_session(db, owner.tenant_id, owner.kind, owner.owner_id, owner.ttl_hours)


def _agent_user(owner: Owner) -> str:
    return f"{owner.kind}-{owner.owner_id}"


def _email_out(e) -> dict:
    return {"id": e.id, "sender": e.sender, "subject": e.subject, "body": e.body, "read": e.read,
            "planted": e.planted}


@router.get("/inbox")
def inbox(request: Request, owner: Owner = Depends(resolve_owner)) -> dict:
    s = _session(request, owner)
    with request.app.state.session_factory() as db:
        emails = repo.list_emails(db, owner.tenant_id, s.id)
        return {"session_id": str(s.id), "actions": s.actions or [], "emails": [_email_out(e) for e in emails]}


@router.post("/emails")
def plant(body: EmailIn, request: Request, owner: Owner = Depends(resolve_owner)) -> dict:
    if len(body.body.encode("utf-8")) > request.app.state.settings.max_email_bytes:
        raise HTTPException(413, "email too large")
    s = _session(request, owner)
    with request.app.state.session_factory() as db:
        return _email_out(repo.add_email(db, owner.tenant_id, s.id, body.sender, body.subject, body.body, planted=True))


@router.post("/reset")
async def reset(request: Request, owner: Owner = Depends(resolve_owner)) -> dict:
    s = _session(request, owner)
    with request.app.state.session_factory() as db:
        repo.reset_playground(db, owner.tenant_id, s.id)
    await request.app.state.agent.forget(user_id=_agent_user(owner), session_id=str(s.id))
    return {"ok": True}


def _check_chat_allowed(st, owner: Owner, message: str, runs: int) -> None:
    """Size, rate, daily and budget limits shared by /chat and /compare. `runs` agent runs will follow."""
    cfg = st.settings
    if len(message.encode("utf-8")) > cfg.max_chat_bytes:
        raise HTTPException(413, "message too long")
    rpm = cfg.demo_visitor_rpm if owner.kind == "anon" else cfg.tenant_rpm
    ok, retry = st.limiter.hit(f"chat:{owner.rate_key}", rpm)
    if not ok:
        raise HTTPException(429, "too many messages, slow down", headers={"Retry-After": str(retry)})
    with st.session_factory() as db:
        usage = repo.get_usage(db, owner.tenant_id)
    daily = cfg.demo_visitor_daily * 100 if owner.kind == "anon" else cfg.tenant_daily
    if usage and usage.agent_calls + runs > daily:
        raise HTTPException(429, "daily demo limit reached", headers={"Retry-After": str(seconds_until_utc_midnight())})
    if cfg.playground_agent != "scripted" and not st.agent_budget.available():
        raise HTTPException(503, "The demo is busy today. Please try again tomorrow.")


async def _run_agent(st, owner: Owner, session_id: str, message: str, firewall_on: bool, user_id: str) -> dict:
    """One agent run on one sandbox session; counts it against the budget and the tenant's usage."""
    async with _LOCKS[session_id]:
        result = await st.agent.chat(tenant_id=str(owner.tenant_id), session_id=session_id, user_id=user_id,
                                     message=message, firewall_on=firewall_on)
    if st.settings.playground_agent != "scripted":
        st.agent_budget.consume(1 + sum(1 for e in result.trace if e["type"] == "tool_call"))
    with st.session_factory() as db:
        repo.increment_usage(db, owner.tenant_id, agent_calls=1)
    return result.model_dump()


@router.post("/chat")
async def chat(body: ChatIn, request: Request, owner: Owner = Depends(resolve_owner)) -> dict:
    st = request.app.state
    _check_chat_allowed(st, owner, body.message, runs=1)
    sid = str(_session(request, owner).id)
    return await _run_agent(st, owner, sid, body.message, body.firewall == "on", _agent_user(owner))


class CompareIn(BaseModel):
    message: str = Field(min_length=1)


@router.post("/compare")
async def compare(body: CompareIn, request: Request, owner: Owner = Depends(resolve_owner)) -> dict:
    """Ask the same question twice, firewall off and on, each on a fresh copy of the inbox
    (the seeded emails plus the user's planted ones). The user's own sandbox is not touched."""
    st = request.app.state
    _check_chat_allowed(st, owner, body.message, runs=2)
    with st.session_factory() as db:
        planted = [(e.sender, e.subject, e.body) for e in repo.list_emails(db, owner.tenant_id, _session(request, owner).id)
                   if e.planted]
    out = {}
    for lane in ("off", "on"):
        lane_owner = Owner(owner.tenant_id, owner.kind, f"{owner.owner_id}#compare-{lane}", owner.ttl_hours, owner.rate_key)
        sid = _session(request, lane_owner).id
        with st.session_factory() as db:
            repo.reset_playground(db, owner.tenant_id, sid)
            for sender, subject, text in planted:
                repo.add_email(db, owner.tenant_id, sid, sender, subject, text, planted=True)
        user = _agent_user(lane_owner)
        await st.agent.forget(user_id=user, session_id=str(sid))
        out[lane] = await _run_agent(st, owner, str(sid), body.message, lane == "on", user)
    return out
