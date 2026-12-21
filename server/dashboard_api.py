from __future__ import annotations

from fastapi import APIRouter, Depends

from server.deps import TenantContext, require_tenant

router = APIRouter(prefix="/app", tags=["dashboard"])


@router.get("/me")
def me(ctx: TenantContext = Depends(require_tenant)) -> dict:
    p = ctx.principal
    return {"user_id": p.user_id, "org_id": p.org_id, "role": p.role, "tenant_id": str(ctx.tenant_id)}
