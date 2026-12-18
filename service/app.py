from __future__ import annotations

import json
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from fastapi import FastAPI

from firewall.config import FirewallConfig, load_config
from firewall.pipeline import Firewall
from firewall.types import InspectRequest, InspectResponse


class DecisionLogger:
    def __init__(self, path: Optional[str]):
        self.path = Path(path) if path else None
        self._lock = threading.Lock()

    def log(self, req: InspectRequest, resp: InspectResponse) -> None:
        if self.path is None:
            return
        rec = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "source": req.source,
            "tool_name": req.tool_name,
            "verdict": resp.verdict.value,
            "latency_ms": round(resp.latency_ms, 2),
            "content_preview": req.content[:200],
            "segments": [s.model_dump(mode="json") for s in resp.segments],
        }
        with self._lock:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(rec) + "\n")


def create_app(firewall: Optional[Firewall] = None, config: Optional[FirewallConfig] = None) -> FastAPI:
    config = config or load_config()
    fw = firewall or Firewall.from_config(config)
    logger = DecisionLogger(config.logging.decision_log)
    app = FastAPI(title="Prompt-Injection Firewall", version="0.1.0")

    @app.post("/inspect", response_model=InspectResponse)
    def inspect(req: InspectRequest) -> InspectResponse:
        resp = fw.inspect(req)
        logger.log(req, resp)
        return resp

    @app.get("/health")
    def health() -> dict:
        judge_ok = fw.judge is None or fw.judge.provider.ping()
        return {
            "status": "ok" if judge_ok else "degraded",
            "classifier_model": fw.classifier.model,
            "judge_model": fw.judge.provider.model if fw.judge else None,
            "judge_enabled": fw.judge is not None,
        }

    return app
