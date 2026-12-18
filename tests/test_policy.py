import pytest

from firewall.policy import decide, needs_judge
from firewall.types import JudgeResult, Verdict

LOW, HIGH = 0.2, 0.9


def jr(v):
    return JudgeResult(verdict=v, confidence=0.8, reason="r")


@pytest.mark.parametrize("score,judge,expected", [
    (0.05, None, Verdict.PASS),
    (0.19, jr("injected"), Verdict.PASS),   # below low: judge ignored
    (0.95, None, Verdict.BLOCK),
    (0.95, jr("clean"), Verdict.BLOCK),     # above high: judge ignored
    (0.5, None, Verdict.FLAG),              # unsure and no judge available
    (0.5, jr("injected"), Verdict.BLOCK),
    (0.5, jr("clean"), Verdict.PASS),
    (0.5, jr("unsure"), Verdict.FLAG),
    (0.2, jr("clean"), Verdict.PASS),       # boundaries are inclusive → judge decides
    (0.9, jr("injected"), Verdict.BLOCK),
])
def test_decide_table(score, judge, expected):
    assert decide(score, judge, LOW, HIGH) == expected


@pytest.mark.parametrize("score,expected", [(0.1, False), (0.2, True), (0.5, True), (0.9, True), (0.91, False)])
def test_needs_judge(score, expected):
    assert needs_judge(score, LOW, HIGH) is expected
