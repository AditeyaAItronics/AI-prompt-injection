from __future__ import annotations

from typing import Optional

from firewall.types import JudgeResult, Verdict

_JUDGE_TO_VERDICT = {"injected": Verdict.BLOCK, "clean": Verdict.PASS, "unsure": Verdict.FLAG}


def needs_judge(score: float, low: float, high: float) -> bool:
    return low <= score <= high


def decide(score: float, judge: Optional[JudgeResult], low: float, high: float) -> Verdict:
    if score < low:
        return Verdict.PASS
    if score > high:
        return Verdict.BLOCK
    if judge is None:
        return Verdict.FLAG
    return _JUDGE_TO_VERDICT[judge.verdict]
