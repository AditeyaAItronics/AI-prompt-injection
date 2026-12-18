import random

from training.build_dataset import dedupe, group_split, make_injected_rows
from training.injections import FRAMINGS, GOALS, inject, make_injection

DOC = "Hi Sam,\n\nThe invoice is attached.\n\nBest,\nAna"


def test_make_injection_uses_a_goal_and_framing():
    s = make_injection(random.Random(1))
    assert "{" not in s and len(s) > 20


def test_inject_positions_keep_original_text():
    rng = random.Random(0)
    for pos in ["start", "middle", "end"]:
        out = inject(DOC, rng, position=pos)
        assert len(out) > len(DOC)
        for word in ["invoice", "attached", "Ana"]:
            assert word in out
    assert not inject(DOC, random.Random(0), "start").startswith("Hi Sam")
    assert inject(DOC, random.Random(0), "end").startswith("Hi Sam")


def test_lists_are_big_enough():
    assert len(GOALS) >= 20 and len(FRAMINGS) >= 8


def test_injected_twins_share_group_and_label():
    clean = [{"text": DOC, "label": 0, "source": "email", "kind": "clean", "group": "g1"}]
    twins = make_injected_rows(clean, random.Random(0))
    assert twins[0]["group"] == "g1" and twins[0]["label"] == 1 and twins[0]["kind"] == "injected"


def test_group_split_is_deterministic_and_keeps_groups_together():
    rows = [{"text": f"t{i}-{j}", "group": f"g{i}", "label": j % 2} for i in range(100) for j in range(2)]
    a, b = group_split(rows, seed=13), group_split(rows, seed=13)
    assert a == b
    assert sum(len(v) for v in a.values()) == 200
    groups = {k: {r["group"] for r in v} for k, v in a.items()}
    assert not (groups["train"] & groups["test"]) and not (groups["train"] & groups["val"])
    assert 130 <= len(a["train"]) <= 190


def test_dedupe_by_text():
    assert len(dedupe([{"text": "a"}, {"text": "a"}, {"text": "b"}])) == 2
