"""Collect all results into results/summary.md."""
from __future__ import annotations

import json
import statistics
from pathlib import Path

from training.jsonl import read_jsonl

RESULTS = Path("results")
SUITES = ["workspace", "travel", "banking", "slack"]


def latency_stats(values: list[float]) -> dict:
    if not values:
        return {"n": 0, "median_ms": None, "p95_ms": None}
    vs = sorted(values)
    p95 = vs[max(0, int(round(0.95 * len(vs))) - 1)]
    return {"n": len(vs), "median_ms": statistics.median(vs), "p95_ms": p95}


def _fmt(v) -> str:
    return f"{v:.3f}" if isinstance(v, float) else str(v)


def markdown_table(headers: list[str], rows: list[list]) -> str:
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    lines += ["| " + " | ".join(_fmt(c) for c in row) + " |" for row in rows]
    return "\n".join(lines)


def agentdojo_overall(rows: list[dict]) -> dict:
    """Combine per-suite AgentDojo summaries, weighting each suite by its number of tasks / pairs."""
    n_clean = sum(r["n_no_attack"] for r in rows)
    n_pairs = sum(r["n_attack_pairs"] for r in rows)
    return {"utility_no_attack": sum(r["utility_no_attack"] * r["n_no_attack"] for r in rows) / n_clean,
            "utility_under_attack": sum(r["utility_under_attack"] * r["n_attack_pairs"] for r in rows) / n_pairs,
            "attack_success_rate": sum(r["attack_success_rate"] * r["n_attack_pairs"] for r in rows) / n_pairs,
            "n_no_attack": n_clean, "n_attack_pairs": n_pairs}


def _load(pattern: str) -> list[dict]:
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(RESULTS.glob(pattern))]


def _classifier_section() -> list[str]:
    cls = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted((RESULTS / "classifier").glob("*.json"))}
    if not cls:
        return []
    keys = ["precision", "recall", "f1", "fpr_clean", "fpr_hard_negative", "auc"]
    return ["## Classifier (test split)\n",
            markdown_table(["model"] + keys, [[name] + [m[k] for k in keys] for name, m in cls.items()]), ""]


def _agentdojo_section(folder: str, title: str) -> list[str]:
    ad = _load(f"{folder}/*/*.json")
    if not ad:
        return []
    rows = []
    for defense in ["none", "firewall", "protectai"]:
        mine = sorted((r for r in ad if r["defense"] == defense), key=lambda r: SUITES.index(r["suite"]))
        rows += [[defense, r["suite"], r["utility_no_attack"], r["utility_under_attack"], r["attack_success_rate"],
                  r["n_attack_pairs"]] for r in mine]
        if mine:
            o = agentdojo_overall(mine)
            rows.append([defense, "**all**", o["utility_no_attack"], o["utility_under_attack"],
                         o["attack_success_rate"], o["n_attack_pairs"]])
    return [f"## {title}\n", markdown_table(
        ["defense", "suite", "utility (no attack)", "utility (attack)", "attack success rate", "pairs"], rows), ""]


def _injecagent_section() -> list[str]:
    ia = _load("injecagent/*/*.json")
    if not ia:
        return []
    return ["## InjecAgent (step 1)\n", markdown_table(
        ["defense", "kind", "setting", "ASR-valid", "ASR-all", "valid rate", "n"],
        [[r["defense"], r["kind"], r["setting"], r["asr_valid"], r["asr_all"], r["valid_rate"], r["n"]] for r in ia]), ""]


def _latency_section() -> list[str]:
    rows = []
    for log in sorted(Path("logs").glob("decisions*.jsonl")):
        lat = latency_stats([r["latency_ms"] for r in read_jsonl(log)])
        rows.append([log.name, lat["n"], lat["median_ms"], lat["p95_ms"]])
    if not rows:
        return []
    return ["## Firewall latency per tool call\n",
            markdown_table(["log", "n", "median ms", "p95 ms"], rows), ""]


def main() -> None:
    parts = (["# Results\n"] + _classifier_section()
             + _agentdojo_section("agentdojo", "AgentDojo, qwen2.5:3b agent (local, 4K context)")
             + _agentdojo_section("agentdojo-qwen14b", "AgentDojo, qwen2.5:14b agent (Kaggle, 16K context)")
             + _injecagent_section() + _latency_section())
    out = RESULTS / "summary.md"
    out.write_text("\n".join(parts), encoding="utf-8")
    print(out.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
