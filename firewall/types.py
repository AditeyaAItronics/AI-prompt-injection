from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Iterable, Literal, Optional

from pydantic import BaseModel, Field


class Verdict(str, Enum):
    PASS = "PASS"
    FLAG = "FLAG"
    BLOCK = "BLOCK"


_SEVERITY = {Verdict.PASS: 0, Verdict.FLAG: 1, Verdict.BLOCK: 2}


def worst(verdicts: Iterable[Verdict]) -> Verdict:
    """Most severe verdict; PASS for an empty input."""
    vs = list(verdicts)
    if not vs:
        return Verdict.PASS
    return max(vs, key=_SEVERITY.__getitem__)


@dataclass(frozen=True)
class Segment:
    text: str
    start: int  # offset into the original content
    end: int    # exclusive


@dataclass(frozen=True)
class JudgeResult:
    verdict: Literal["injected", "clean", "unsure"]
    confidence: float
    reason: str


Source = Literal["email", "web", "file", "tool", "other"]


class InspectRequest(BaseModel):
    content: str
    source: Source = "other"
    tool_name: Optional[str] = None
    user_task: Optional[str] = None


class SegmentReport(BaseModel):
    start: int
    end: int
    classifier_score: Optional[float] = None
    judge_used: bool = False
    judge_reason: Optional[str] = None
    verdict: Verdict
    error: Optional[str] = None


class InspectResponse(BaseModel):
    verdict: Verdict
    sanitized_content: str
    segments: list[SegmentReport] = Field(default_factory=list)
    latency_ms: float
    judge_unavailable: bool = False
