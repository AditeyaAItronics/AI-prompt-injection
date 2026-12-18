"""Fine-tune ProtectAI DeBERTa on data/processed. Runs on Kaggle (T4/P100) or a local GPU."""
from __future__ import annotations

import argparse
from pathlib import Path

from training.jsonl import read_jsonl


def parse_args(argv=None) -> argparse.Namespace:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", default="data/processed")
    ap.add_argument("--base-model", default="protectai/deberta-v3-base-prompt-injection-v2")
    ap.add_argument("--out-dir", default="models/firewall-deberta")
    ap.add_argument("--epochs", type=float, default=3)
    ap.add_argument("--lr", type=float, default=2e-5)
    ap.add_argument("--batch-size", type=int, default=8)
    ap.add_argument("--grad-accum", type=int, default=2)
    ap.add_argument("--max-length", type=int, default=512)
    ap.add_argument("--limit", type=int, default=0, help="use only the first N rows per split (smoke test)")
    return ap.parse_args(argv)


def label_rows(rows: list[dict], inj: int, limit: int = 0) -> list[dict]:
    """Map our 0/1 labels onto the model's own label ids (ProtectAI: 1 = INJECTION)."""
    rows = rows[:limit] if limit else rows
    return [{"text": r["text"], "labels": inj if r["label"] == 1 else 1 - inj} for r in rows]


def version_kwargs(params) -> dict:
    """Keyword names that changed across transformers versions (4.x vs 5.x)."""
    kw = {"warmup_ratio": 0.06} if "warmup_ratio" in params else {"warmup_steps": 0.06}
    kw["eval_strategy" if "eval_strategy" in params else "evaluation_strategy"] = "epoch"
    return kw


def training_args(args: argparse.Namespace, fp16: bool):
    import inspect

    from transformers import TrainingArguments
    params = inspect.signature(TrainingArguments).parameters
    return TrainingArguments(
        output_dir=str(Path(args.out_dir) / "checkpoints"),
        num_train_epochs=args.epochs,
        learning_rate=args.lr,
        per_device_train_batch_size=args.batch_size,
        per_device_eval_batch_size=args.batch_size * 2,
        gradient_accumulation_steps=args.grad_accum,
        weight_decay=0.01,
        save_strategy="epoch",
        save_total_limit=1,
        load_best_model_at_end=True,
        metric_for_best_model="f1_injection",
        fp16=fp16,
        logging_steps=50,
        report_to="none",
        **version_kwargs(params),
    )


def main() -> None:
    args = parse_args()

    import numpy as np
    import torch
    from datasets import Dataset
    from sklearn.metrics import f1_score
    from transformers import (AutoModelForSequenceClassification, AutoTokenizer,
                              DataCollatorWithPadding, Trainer)

    from firewall.detectors.classifier import injection_label_index

    tok = AutoTokenizer.from_pretrained(args.base_model)
    model = AutoModelForSequenceClassification.from_pretrained(args.base_model)
    inj = injection_label_index(model.config.id2label)

    def load(name: str) -> Dataset:
        rows = label_rows(read_jsonl(Path(args.data_dir, f"{name}.jsonl")), inj, args.limit)
        return Dataset.from_list(rows).map(
            lambda b: tok(b["text"], truncation=True, max_length=args.max_length), batched=True)

    def metrics(p):
        preds = np.argmax(p.predictions, axis=-1)
        return {"f1_injection": f1_score(p.label_ids == inj, preds == inj)}

    trainer = Trainer(model=model, args=training_args(args, fp16=torch.cuda.is_available()),
                      train_dataset=load("train"), eval_dataset=load("val"),
                      data_collator=DataCollatorWithPadding(tok), compute_metrics=metrics)
    trainer.train()
    trainer.save_model(args.out_dir)
    tok.save_pretrained(args.out_dir)
    print("saved to", args.out_dir, trainer.evaluate())


if __name__ == "__main__":
    main()
