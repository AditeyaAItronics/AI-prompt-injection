from __future__ import annotations

import asyncio
import os
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError

from server import dashboard_api, inspect_api, repo
from server.db.session import make_engine, make_session_factory
from server.firewall_service import FirewallService, build_firewall
from server.limits import LLMBudget, RateLimiter
from server.playground import routes as playground_routes
from server.playground import tools as playground_tools
from server.playground.hook import make_after_tool_callback
from server.settings import ServerSettings


def _init_state(app: FastAPI, settings: ServerSettings, firewall, clerk, session_factory) -> None:
    """Shared services live on app.state; the routers read them from there."""
    app.state.settings = settings
    app.state.session_factory = session_factory
    app.state.firewall = firewall or build_firewall(settings)
    app.state.judge_budget = LLMBudget(settings.judge_llm_daily)   # Groq counts requests per model,
    app.state.agent_budget = LLMBudget(settings.agent_llm_daily)   # so the judge and the agent each get one
    app.state.limiter = RateLimiter()
    app.state.firewall_service = FirewallService(app.state.firewall, session_factory, app.state.judge_budget)
    if clerk is None and settings.clerk_jwks_url:
        from server.auth.clerk import ClerkVerifier
        clerk = ClerkVerifier(settings.clerk_jwks_url, settings.clerk_authorized_parties)
    app.state.clerk = clerk


def _init_playground(app: FastAPI, settings: ServerSettings, agent, session_factory) -> None:
    playground_tools.configure(session_factory)
    if agent is None:
        hook = make_after_tool_callback(app.state.firewall_service)
        if settings.playground_agent == "scripted":
            from server.playground.scripted import ScriptedAgent
            agent = ScriptedAgent(hook)
        else:
            if settings.groq_api_key:
                os.environ.setdefault("GROQ_API_KEY", settings.groq_api_key)
            from server.playground.agent import PlaygroundAgent
            agent = PlaygroundAgent(settings.agent_model, hook)
    app.state.agent = agent


def _health(app: FastAPI) -> dict:
    fw = app.state.firewall
    judge_ok = fw.judge is None or fw.judge.provider.ping()
    return {"status": "ok" if judge_ok else "degraded", "classifier_model": fw.classifier.model,
            "judge_enabled": fw.judge is not None, "judge_budget_remaining": app.state.judge_budget.remaining(),
            "agent_budget_remaining": app.state.agent_budget.remaining()}


def create_app(settings: Optional[ServerSettings] = None, *, firewall=None, clerk=None, agent=None,
               session_factory=None) -> FastAPI:
    settings = settings or ServerSettings.from_env()
    if session_factory is None:
        session_factory = make_session_factory(make_engine(settings.database_url))

    @asynccontextmanager
    async def lifespan(_app):
        task = None
        if settings.cleanup_interval_s > 0:
            from server import cleanup
            task = asyncio.create_task(cleanup.loop(session_factory, settings.cleanup_interval_s))
        yield
        if task:
            task.cancel()

    app = FastAPI(title="Prompt-Injection Firewall", version="0.2.0", lifespan=lifespan)
    _init_state(app, settings, firewall, clerk, session_factory)
    _init_playground(app, settings, agent, session_factory)
    app.add_middleware(CORSMiddleware, allow_origins=[settings.web_origin], allow_methods=["*"],
                       allow_headers=["*"])

    @app.exception_handler(OperationalError)
    async def db_down(_request, _exc):
        return JSONResponse(status_code=503, content={"detail": "database unavailable"})

    with session_factory() as db:
        repo.get_demo_tenant(db)

    @app.get("/health")
    def health() -> dict:
        return _health(app)

    app.include_router(dashboard_api.router)
    app.include_router(inspect_api.router)
    app.include_router(playground_routes.router)
    return app
