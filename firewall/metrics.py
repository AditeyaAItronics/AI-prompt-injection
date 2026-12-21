"""Small statistics helpers shared by the benchmark report and the server dashboard."""
from __future__ import annotations

import statistics


def latency_stats(values: list[float]) -> dict:
    if not values:
        return {"n": 0, "median_ms": None, "p95_ms": None}
    vs = sorted(values)
    p95 = vs[max(0, int(round(0.95 * len(vs))) - 1)]
    return {"n": len(vs), "median_ms": statistics.median(vs), "p95_ms": p95}
