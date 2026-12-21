import pytest

pytest.importorskip("sklearn")  # in the ml extra; CI installs it so this still runs there

from training.evaluate_classifier import compute_metrics


def test_metrics_basic():
    scores = [0.9, 0.8, 0.2, 0.7, 0.1, 0.6]
    labels = [1, 1, 1, 0, 0, 0]
    kinds = ["injected", "injected", "injected", "hard_negative", "clean", "hard_negative"]
    m = compute_metrics(scores, labels, kinds, threshold=0.5)
    assert m["n"] == 6
    assert round(m["recall"], 3) == 0.667
    assert round(m["precision"], 3) == 0.5
    assert m["fpr_hard_negative"] == 1.0
    assert m["fpr_clean"] == 0.0
    assert 0.0 <= m["auc"] <= 1.0
