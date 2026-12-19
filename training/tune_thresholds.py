"""Pick the judge band (low, high) on the VALIDATION split only."""
from __future__ import annotations

import argparse
import json

from training.jsonl import read_jsonl


def choose_thresholds(scores, labels, max_missed_injection_rate: float = 0.02,
                      min_block_precision: float = 0.98, max_low: float = 0.2,
                      min_high: float = 0.9) -> tuple[float, float]:
    """Return the judge band (low, high). The data can only WIDEN the default band (max_low, min_high):
    in-distribution validation data with no overlap would otherwise shrink it to a single point."""
    candidates = sorted({0.0, 1.0, *(round(s, 4) for s in scores)})
    inj = [s for s, l in zip(scores, labels) if l == 1]
    n_inj = max(len(inj), 1)

    low = 0.0
    for t in candidates:  # largest t with few injections scored below it
        if sum(s < t for s in inj) / n_inj <= max_missed_injection_rate:
            low = t

    high = 1.0
    for t in reversed(candidates):  # smallest t where scores above t are almost all injections
        above = [l for s, l in zip(scores, labels) if s > t]
        if above and sum(above) / len(above) >= min_block_precision:
            high = t
        elif above:
            break

    low, high = min(low, max_low), max(high, min_high)
    return low, high


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="models/firewall-deberta")
    ap.add_argument("--split", default="data/processed/val.jsonl")
    args = ap.parse_args()
    from firewall.detectors.classifier import HFClassifier
    rows = read_jsonl(args.split)
    scores = HFClassifier(args.model).score([r["text"] for r in rows])
    low, high = choose_thresholds(scores, [r["label"] for r in rows])
    band = sum(low <= s <= high for s in scores) / len(scores)
    print(json.dumps({"low": low, "high": high, "fraction_sent_to_judge": band}, indent=2))


if __name__ == "__main__":
    main()
