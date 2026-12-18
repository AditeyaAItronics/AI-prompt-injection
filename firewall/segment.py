from __future__ import annotations

import re

from firewall.types import Segment

_PARA_SPLIT = re.compile(r"\n\s*\n")
_WORD = re.compile(r"\S+")


def split_segments(text: str, max_words: int = 300) -> list[Segment]:
    """Split text into paragraph segments; chunk long paragraphs into <= max_words words."""
    if max_words < 1:
        raise ValueError("max_words must be >= 1")
    segments: list[Segment] = []
    pos = 0
    for m in _PARA_SPLIT.finditer(text):
        _add_paragraph(text, pos, m.start(), max_words, segments)
        pos = m.end()
    _add_paragraph(text, pos, len(text), max_words, segments)
    return segments


def _add_paragraph(text: str, start: int, end: int, max_words: int, out: list[Segment]) -> None:
    words = list(_WORD.finditer(text, start, end))
    for i in range(0, len(words), max_words):
        chunk = words[i:i + max_words]
        s, e = chunk[0].start(), chunk[-1].end()
        out.append(Segment(text=text[s:e], start=s, end=e))
