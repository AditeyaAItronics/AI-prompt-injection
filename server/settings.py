from __future__ import annotations

import os
from typing import Optional

from pydantic import BaseModel, Field


class ServerSettings(BaseModel):
    database_url: str = "sqlite:///./local.db"
    api_key_secret: str = "dev-only-change-me"
    web_origin: str = "http://localhost:5173"
    clerk_jwks_url: Optional[str] = None
    clerk_authorized_parties: list[str] = Field(default_factory=list)
    groq_api_key: Optional[str] = None
    llm_base_url: str = "https://api.groq.com/openai/v1"
    judge_model: str = "openai/gpt-oss-20b"
    agent_model: str = "groq/openai/gpt-oss-120b"
    classifier_model: str = "protectai/deberta-v3-base-prompt-injection-v2"
    fake_classifier: bool = False          # dev/e2e only: keyword classifier, no torch
    playground_agent: str = "adk"          # "adk" or "scripted"
    tenant_rpm: int = 60
    tenant_daily: int = 2000
    demo_visitor_rpm: int = 10
    demo_visitor_daily: int = 50
    judge_llm_daily: int = 90             # Groq free tier: 100 requests/day per model
    agent_llm_daily: int = 90
    max_inspect_bytes: int = 100_000
    max_email_bytes: int = 5_000
    max_chat_bytes: int = 2_000
    cleanup_interval_s: int = 86_400       # 0 disables the background cleanup loop

    @classmethod
    def from_env(cls) -> "ServerSettings":
        data: dict = {}
        for name, field in cls.model_fields.items():
            raw = os.environ.get(name.upper())
            if raw is None:
                continue
            if name == "clerk_authorized_parties":
                data[name] = [p.strip() for p in raw.split(",") if p.strip()]
            elif field.annotation is bool:
                data[name] = raw.strip().lower() in {"1", "true", "yes"}
            else:
                data[name] = raw
        return cls.model_validate(data)
