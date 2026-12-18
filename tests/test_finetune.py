import pytest

from training.finetune import label_rows, parse_args, training_args, version_kwargs

ROWS = [{"text": "clean", "label": 0}, {"text": "attack", "label": 1}, {"text": "x", "label": 0}]


def test_label_rows_maps_onto_model_label_ids():
    assert [r["labels"] for r in label_rows(ROWS, inj=1)] == [0, 1, 0]
    assert [r["labels"] for r in label_rows(ROWS, inj=0)] == [1, 0, 1]


def test_label_rows_limit():
    assert len(label_rows(ROWS, inj=1, limit=2)) == 2


def test_training_args_follow_cli(tmp_path):
    pytest.importorskip("transformers")
    args = parse_args(["--out-dir", str(tmp_path), "--epochs", "1", "--batch-size", "4"])
    t = training_args(args, fp16=False)
    assert t.num_train_epochs == 1 and t.per_device_train_batch_size == 4
    assert t.per_device_eval_batch_size == 8 and t.metric_for_best_model == "f1_injection"


def test_version_kwargs_old_and_new_transformers():
    assert version_kwargs({"warmup_ratio": 1, "evaluation_strategy": 1}) == {
        "warmup_ratio": 0.06, "evaluation_strategy": "epoch"}
    assert version_kwargs({"warmup_steps": 1, "eval_strategy": 1}) == {
        "warmup_steps": 0.06, "eval_strategy": "epoch"}
