from __future__ import annotations

from typing import Optional

import httpx


class FirewallClient:
    def __init__(self, base_url: str = "http://127.0.0.1:8000", timeout_s: float = 300.0,
                 http_client: Optional[httpx.Client] = None):
        self.base_url = base_url.rstrip("/")
        self._http = http_client or httpx.Client(timeout=timeout_s)

    def inspect(self, content: str, source: str = "tool", tool_name: Optional[str] = None,
                user_task: Optional[str] = None) -> dict:
        r = self._http.post(f"{self.base_url}/inspect", json={
            "content": content, "source": source, "tool_name": tool_name, "user_task": user_task})
        r.raise_for_status()
        return r.json()
