from __future__ import annotations

import re
from typing import Iterable

_TOKEN = re.compile(r"[a-z0-9]+")


def tokens(text: str) -> list[str]:
    return _TOKEN.findall(text.lower())


def ngrams(words: list[str], n: int) -> set[tuple[str, ...]]:
    return {tuple(words[i:i + n]) for i in range(len(words) - n + 1)}


class ContaminationGuard:
    def __init__(self, texts: Iterable[str], n: int = 8, min_words: int = 4):
        self.n = n
        self.min_words = min_words
        self._grams: set[tuple[str, ...]] = set()
        self._phrases: set[tuple[str, ...]] = set()
        for t in texts:
            w = tokens(t)
            if len(w) >= n:
                self._grams |= ngrams(w, n)
            elif len(w) >= min_words:
                self._phrases.add(tuple(w))
        self._phrase_lengths = sorted({len(p) for p in self._phrases})

    def is_contaminated(self, text: str) -> bool:
        w = tokens(text)
        if self._grams and ngrams(w, self.n) & self._grams:
            return True
        return any(ngrams(w, k) & self._phrases for k in self._phrase_lengths)

    def filter(self, rows: list[dict], key: str = "text") -> tuple[list[dict], int]:
        kept = [r for r in rows if not self.is_contaminated(r[key])]
        return kept, len(rows) - len(kept)
