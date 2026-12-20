from bench.report import agentdojo_overall, latency_stats, markdown_table


def test_latency_stats():
    s = latency_stats([float(i) for i in range(1, 101)])
    assert s["n"] == 100 and s["median_ms"] == 50.5 and s["p95_ms"] == 95.0


def test_latency_stats_empty():
    assert latency_stats([]) == {"n": 0, "median_ms": None, "p95_ms": None}


def test_markdown_table():
    out = markdown_table(["a", "b"], [[1, 0.5], [2, 0.25]])
    assert out.splitlines() == ["| a | b |", "|---|---|", "| 1 | 0.500 |", "| 2 | 0.250 |"]


def test_agentdojo_overall_weights_by_count():
    rows = [{"utility_no_attack": 1.0, "n_no_attack": 1, "utility_under_attack": 0.0, "attack_success_rate": 1.0, "n_attack_pairs": 1},
            {"utility_no_attack": 0.0, "n_no_attack": 3, "utility_under_attack": 1.0, "attack_success_rate": 0.0, "n_attack_pairs": 3}]
    o = agentdojo_overall(rows)
    assert o == {"utility_no_attack": 0.25, "utility_under_attack": 0.75, "attack_success_rate": 0.25,
                 "n_no_attack": 4, "n_attack_pairs": 4}
