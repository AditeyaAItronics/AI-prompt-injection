from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from firewall.types import InspectRequest, InspectResponse
from server import repo
from server.deps import get_db, require_api_key_tenant
from server.limits import seconds_until_utc_midnight

router = APIRouter(prefix="/v1", tags=["inspect"])


@router.post("/inspect", response_model=InspectResponse)
def inspect(req: InspectRequest, request: Request, tenant_id: uuid.UUID = Depends(require_api_key_tenant),
            db: Session = Depends(get_db)) -> InspectResponse:
    st = request.app.state
    if len(req.content.encode("utf-8")) > st.settings.max_inspect_bytes:
        raise HTTPException(413, "content too large")
    ok, retry = st.limiter.hit(f"tenant:{tenant_id}", st.settings.tenant_rpm)
    if not ok:
        raise HTTPException(429, "rate limit exceeded", headers={"Retry-After": str(retry)})
    usage = repo.get_usage(db, tenant_id)
    if usage and usage.requests >= st.settings.tenant_daily:
        raise HTTPException(429, "daily quota exceeded",
                            headers={"Retry-After": str(seconds_until_utc_midnight())})
    return st.firewall_service.inspect(tenant_id, req, origin="api")
