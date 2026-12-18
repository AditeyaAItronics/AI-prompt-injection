from __future__ import annotations

import time
from typing import Optional

from firewall.config import FirewallConfig
from firewall.detectors.classifier import Classifier
from firewall.detectors.judge import Judge, JudgeError
from firewall.policy import decide, needs_judge
from firewall.sanitize import rebuild
from firewall.segment import split_segments
from firewall.tagging import wrap_untrusted
from firewall.types import InspectRequest, InspectResponse, SegmentReport, Verdict, worst


class Firewall:
    def __init__(self, config: FirewallConfig, classifier: Classifier, judge: Optional[Judge] = None):
        self.config = config
        self.classifier = classifier
        self.judge = judge

    @classmethod
    def from_config(cls, config: FirewallConfig) -> "Firewall":
        from firewall.detectors.classifier import HFClassifier
        from firewall.llm.openai_compat import make_provider

        c = config.classifier
        classifier = HFClassifier(c.model, c.device, c.max_length, c.batch_size)
        judge = None
        if config.judge.enabled:
            judge = Judge(make_provider(config.provider), config.judge.timeout_s, config.judge.max_retries)
        return cls(config, classifier, judge)

    def inspect(self, req: InspectRequest) -> InspectResponse:
        t0 = time.perf_counter()
        cfg = self.config
        segments = split_segments(req.content, cfg.segment.max_words)
        scanned = segments[:cfg.segment.max_segments]

        scores: list[Optional[float]]
        cls_error: Optional[str] = None
        try:
            scores = list(self.classifier.score([s.text for s in scanned]))
        except Exception as e:
            scores = [None] * len(scanned)
            cls_error = f"classifier error: {type(e).__name__}: {e}"

        reports: list[SegmentReport] = []
        for seg, score in zip(scanned, scores):
            reports.append(self._decide_segment(seg.start, seg.end, seg.text, score, cls_error, req))
        for seg in segments[cfg.segment.max_segments:]:
            reports.append(SegmentReport(start=seg.start, end=seg.end, verdict=Verdict.FLAG,
                                         error="not scanned: segment limit reached"))

        verdicts = [r.verdict for r in reports]
        sanitized = wrap_untrusted(rebuild(req.content, segments, verdicts), req.source)
        return InspectResponse(verdict=worst(verdicts), sanitized_content=sanitized,
                               segments=reports, latency_ms=(time.perf_counter() - t0) * 1000)

    def _decide_segment(self, start, end, text, score, cls_error, req) -> SegmentReport:
        t = self.config.thresholds
        if score is None:
            return SegmentReport(start=start, end=end, verdict=self.config.failure.on_classifier_error,
                                 error=cls_error)
        if not needs_judge(score, t.low, t.high) or self.judge is None:
            return SegmentReport(start=start, end=end, classifier_score=score,
                                 verdict=decide(score, None, t.low, t.high))
        try:
            jr = self.judge.judge(text, req.user_task, req.source, req.tool_name)
        except JudgeError as e:
            return SegmentReport(start=start, end=end, classifier_score=score, judge_used=True,
                                 verdict=self.config.failure.on_judge_error, error=f"judge error: {e}")
        return SegmentReport(start=start, end=end, classifier_score=score, judge_used=True,
                             judge_reason=jr.reason, verdict=decide(score, jr, t.low, t.high))
