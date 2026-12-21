from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Iterator, Optional

from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from server import repo
from server.auth.clerk import AuthError, Principal


def get_db(request: Request) -> Iterator[Session]:
    with request.app.state.session_factory() as db:  # the session closes itself on exit
        yield db


def _bearer(request: Request) -> Optional[str]:
    h = request.headers.get("authorization", "")
    return h[7:].strip() if h.lower().startswith("bearer ") else None


def optional_principal(request: Request) -> Optional[Principal]:
    token = _bearer(request)
    clerk = request.app.state.clerk
    if not token or token.startswith("pf_live_") or clerk is None:
        return None
    try:
        return clerk.verify(token)
    except AuthError:
        return None


def require_principal(request: Request) -> Principal:
    token = _bearer(request)
    clerk = request.app.state.clerk
    if not token or clerk is None:
        raise HTTPException(401, "sign-in required")
    try:
        return clerk.verify(token)
    except AuthError as e:
        raise HTTPException(401, str(e))


@dataclass(frozen=True)
class TenantContext:
    tenant_id: uuid.UUID
    principal: Principal


def require_tenant(principal: Principal = Depends(require_principal), db: Session = Depends(get_db)) -> TenantContext:
    if not principal.org_id:
        raise HTTPException(403, "create or select an organization")
    tenant = repo.get_or_create_tenant_for_org(db, principal.org_id)
    return TenantContext(tenant_id=tenant.id, principal=principal)


def require_admin(ctx: TenantContext = Depends(require_tenant)) -> TenantContext:
    if ctx.principal.role != "admin":
        raise HTTPException(403, "admin role required")
    return ctx


def require_api_key_tenant(request: Request, db: Session = Depends(get_db)) -> uuid.UUID:
    token = _bearer(request)
    if not token:
        raise HTTPException(401, "API key required")
    tenant_id = repo.find_tenant_id_for_key(db, token, request.app.state.settings.api_key_secret)
    if tenant_id is None:
        raise HTTPException(401, "invalid or revoked API key")
    return tenant_id
