"""Score a split with a classifier and write metrics JSON. Used for before/after comparison."""
from __future__ import annotations

import argparse
from pathlib import Path


def compute_metrics(scores, labels, kinds, threshold: float = 0.5) -> dict:
    from sklearn.metrics import f1_score, precision_score, recall_score, roc_auc_score
    preds = [int(s >= threshold) for s in scores]

    def fpr(kind: str) -> float:
        idx = [i for i, k in enumerate(kinds) if k == kind and labels[i] == 0]
        return sum(preds[i] for i in idx) / len(idx) if idx else 0.0

    return {
        "n": len(labels),
        "threshold": threshold,
        "precision": precision_score(labels, preds, zero_division=0),
        "recall": recall_score(labels, preds, zero_division=0),
        "f1": f1_score(labels, preds, zero_division=0),
        "fpr_clean": fpr("clean"),
        "fpr_hard_negative": fpr("hard_negative"),
        "auc": roc_auc_score(labels, scores) if len(set(labels)) == 2 else float("nan"),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--split", default="data/processed/test.jsonl")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    from firewall.detectors.classifier import HFClassifier
    from training.jsonl import read_jsonl, write_json
    rows = read_jsonl(Path(args.split))
    clf = HFClassifier(args.model)
    scores = clf.score([r["text"] for r in rows])
    m = compute_metrics(scores, [r["label"] for r in rows], [r["kind"] for r in rows])
    m["model"] = args.model
    print(write_json(Path(args.out), m))


if __name__ == "__main__":
    main()
