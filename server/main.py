from __future__ import annotations

from typing import Optional

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError

from server import dashboard_api, repo
from server.db.session import make_engine, make_session_factory
from server.settings import ServerSettings


def create_app(settings: Optional[ServerSettings] = None, *, firewall=None, clerk=None, agent=None,
               session_factory=None) -> FastAPI:
    settings = settings or ServerSettings.from_env()
    if session_factory is None:
        session_factory = make_session_factory(make_engine(settings.database_url))

    app = FastAPI(title="Prompt-Injection Firewall", version="0.2.0")
    app.state.settings = settings
    app.state.session_factory = session_factory
    if clerk is None and settings.clerk_jwks_url:
        from server.auth.clerk import ClerkVerifier
        clerk = ClerkVerifier(settings.clerk_jwks_url, settings.clerk_authorized_parties)
    app.state.clerk = clerk
    app.add_middleware(CORSMiddleware, allow_origins=[settings.web_origin], allow_methods=["*"],
                       allow_headers=["*"])

    @app.exception_handler(OperationalError)
    async def db_down(_request, _exc):
        return JSONResponse(status_code=503, content={"detail": "database unavailable"})

    with session_factory() as db:
        repo.get_demo_tenant(db)

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok"}

    app.include_router(dashboard_api.router)
    return app
