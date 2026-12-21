from bench.report import latency_stats as report_latency_stats
from firewall.metrics import latency_stats


def test_latency_stats_median_and_p95():
    s = latency_stats([float(i) for i in range(1, 101)])
    assert s == {"n": 100, "median_ms": 50.5, "p95_ms": 95.0}


def test_latency_stats_empty():
    assert latency_stats([]) == {"n": 0, "median_ms": None, "p95_ms": None}


def test_report_reuses_the_shared_helper():
    assert report_latency_stats is latency_stats
