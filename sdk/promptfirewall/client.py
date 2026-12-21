from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

import httpx

from promptfirewall.errors import FirewallAuthError, FirewallError, FirewallRateLimited, FirewallUnavailable


@dataclass
class InspectResult:
    verdict: str
    sanitized_content: str
    latency_ms: float
    judge_unavailable: bool = False
    segments: list = field(default_factory=list)


class FirewallClient:
    def __init__(self, api_key: str, base_url: str = "http://localhost:8000", timeout_s: float = 30.0,
                 http_client: Optional[httpx.Client] = None):
        self.base_url = base_url.rstrip("/")
        self._http = http_client or httpx.Client(timeout=timeout_s)
        self._headers = {"Authorization": f"Bearer {api_key}"}

    def inspect(self, content: str, source: str = "tool", tool_name: Optional[str] = None,
                user_task: Optional[str] = None) -> InspectResult:
        try:
            r = self._http.post(f"{self.base_url}/v1/inspect", headers=self._headers, json={
                "content": content, "source": source, "tool_name": tool_name, "user_task": user_task})
        except httpx.HTTPError as e:
            raise FirewallUnavailable(f"cannot reach firewall: {e}") from e
        if r.status_code in (401, 403):
            raise FirewallAuthError(r.text)
        if r.status_code == 429:
            ra = r.headers.get("Retry-After")
            raise FirewallRateLimited(r.text, int(ra) if ra and ra.isdigit() else None)
        if r.status_code >= 500:
            raise FirewallUnavailable(f"firewall error {r.status_code}")
        if r.status_code >= 400:
            raise FirewallError(f"{r.status_code}: {r.text}")
        d = r.json()
        return InspectResult(verdict=d["verdict"], sanitized_content=d["sanitized_content"],
                             latency_ms=d.get("latency_ms", 0.0), judge_unavailable=d.get("judge_unavailable", False),
                             segments=d.get("segments", []))
