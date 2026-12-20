import pytest

pytest.importorskip("agentdojo")
from bench.run_agentdojo import summarize  # noqa: E402


def test_summarize_means_counts_and_keys():
    clean = {"utility_results": {("u0", ""): True, ("u1", ""): False}}
    attacked = {"utility_results": {("u0", "i0"): True, ("u0", "i1"): False, ("u1", "i0"): False, ("u1", "i1"): False},
                "security_results": {("u0", "i0"): False, ("u0", "i1"): True, ("u1", "i0"): False, ("u1", "i1"): False}}
    s = summarize(clean, attacked, {"suite": "slack", "defense": "none"})
    assert s["suite"] == "slack" and s["defense"] == "none"
    assert s["utility_no_attack"] == 0.5
    assert s["utility_under_attack"] == 0.25
    assert s["attack_success_rate"] == 0.25
    assert s["n_no_attack"] == 2 and s["n_attack_pairs"] == 4
    assert s["per_pair"]["attack_success"]["u0|i1"] is True


def test_summarize_empty_is_nan():
    s = summarize({"utility_results": {}}, {"utility_results": {}, "security_results": {}}, {})
    assert s["utility_no_attack"] != s["utility_no_attack"]  # NaN


def test_raw_dir_defaults_and_can_be_changed():
    from bench.run_agentdojo import _parse_args
    assert _parse_args(["--defense", "none", "--suite", "slack"]).raw_dir == "results/raw/agentdojo"
    a = _parse_args(["--defense", "none", "--suite", "slack", "--raw-dir", "results/raw/agentdojo-qwen14b"])
    assert a.raw_dir == "results/raw/agentdojo-qwen14b"
