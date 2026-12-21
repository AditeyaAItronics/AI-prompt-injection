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


def test_agentdojo_section_reads_the_given_folder(tmp_path, monkeypatch):
    import json
    import bench.report as report
    monkeypatch.setattr(report, "RESULTS", tmp_path)
    for defense, asr in [("none", 0.5), ("firewall", 0.0)]:
        d = tmp_path / "agentdojo-qwen14b" / defense
        d.mkdir(parents=True)
        (d / "slack.json").write_text(json.dumps({
            "suite": "slack", "defense": defense, "utility_no_attack": 0.5, "n_no_attack": 2,
            "utility_under_attack": 0.25, "attack_success_rate": asr, "n_attack_pairs": 4}))
    out = "\n".join(report._agentdojo_section("agentdojo-qwen14b", "AgentDojo, qwen2.5:14b"))
    assert "## AgentDojo, qwen2.5:14b" in out
    assert "| none | slack | 0.500 | 0.250 | 0.500 | 4 |" in out
    assert "| firewall | **all** | 0.500 | 0.250 | 0.000 | 4 |" in out
    assert report._agentdojo_section("missing", "x") == []
