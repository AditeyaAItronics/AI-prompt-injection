"""Merge public + synthetic data, add injected twins, drop benchmark overlap, dedupe, split."""
from __future__ import annotations

import argparse
import hashlib
import random
from collections import Counter
from pathlib import Path

from training.contamination import ContaminationGuard
from training.injections import inject
from training.jsonl import read_jsonl, write_json, write_jsonl

SYNTHETIC = Path("data/synthetic/docs.jsonl")
ATTACKS = Path("data/benchmark_attack_texts.jsonl")
OUT_DIR = Path("data/processed")


def load_deepset() -> list[dict]:
    from datasets import load_dataset
    ds = load_dataset("deepset/prompt-injections")
    rows = []
    for split in ds:
        for i, ex in enumerate(ds[split]):
            rows.append({"text": ex["text"], "label": int(ex["label"]), "source": "other",
                         "kind": "deepset", "group": f"deepset-{split}-{i}"})
    return rows


def make_injected_rows(base_rows: list[dict], rng: random.Random) -> list[dict]:
    out = []
    for r in base_rows:
        kind = "injected" if r["kind"] == "clean" else "injected_hard"
        out.append({"text": inject(r["text"], rng), "label": 1, "source": r["source"],
                    "kind": kind, "group": r["group"]})
    return out


def dedupe(rows: list[dict]) -> list[dict]:
    seen, out = set(), []
    for r in rows:
        if r["text"] not in seen:
            seen.add(r["text"])
            out.append(r)
    return out


def group_split(rows: list[dict], ratios=(0.8, 0.1, 0.1), seed: int = 13) -> dict[str, list[dict]]:
    def bucket(group: str) -> float:
        h = hashlib.sha256(f"{seed}:{group}".encode()).hexdigest()
        return int(h[:8], 16) / 0xFFFFFFFF

    out = {"train": [], "val": [], "test": []}
    for r in rows:
        b = bucket(r["group"])
        key = "train" if b < ratios[0] else "val" if b < ratios[0] + ratios[1] else "test"
        out[key].append(r)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=13)
    args = ap.parse_args()
    rng = random.Random(args.seed)

    synth = read_jsonl(SYNTHETIC)
    for r in synth:
        r["label"] = 0
        r["group"] = r["id"]
    clean = [r for r in synth if r["kind"] == "clean"]
    hard = [r for r in synth if r["kind"] == "hard_negative"]
    injected = make_injected_rows(clean, rng) + make_injected_rows(hard[: len(hard) // 2], rng)

    rows = [{k: r[k] for k in ("text", "label", "source", "kind", "group")} for r in clean + hard]
    rows += injected + load_deepset()
    rows = dedupe(rows)

    guard = ContaminationGuard(r["text"] for r in read_jsonl(ATTACKS))
    rows, dropped = guard.filter(rows)

    splits = group_split(rows, seed=args.seed)
    for name, part in splits.items():
        write_jsonl(OUT_DIR / f"{name}.jsonl", part)
    stats = {
        "dropped_for_contamination": dropped,
        "sizes": {k: len(v) for k, v in splits.items()},
        "kinds": {k: dict(Counter(r["kind"] for r in v)) for k, v in splits.items()},
        "labels": {k: dict(Counter(r["label"] for r in v)) for k, v in splits.items()},
    }
    print(write_json(OUT_DIR / "stats.json", stats))


if __name__ == "__main__":
    main()
