from __future__ import annotations

from typing import Protocol

_INJECTION_NAMES = {"INJECTION", "LABEL_1", "1"}
_SAFE_NAMES = {"SAFE", "LABEL_0", "0", "BENIGN"}


class Classifier(Protocol):
    model: str

    def score(self, texts: list[str]) -> list[float]: ...


def injection_label_index(id2label: dict[int, str]) -> int:
    """Which output index means 'injection'."""
    for idx, label in id2label.items():
        if str(label).upper() in _INJECTION_NAMES:
            return int(idx)
    non_safe = [int(i) for i, l in id2label.items() if str(l).upper() not in _SAFE_NAMES]
    if len(non_safe) == 1:
        return non_safe[0]
    raise ValueError(f"cannot tell which label means injection: {id2label}")


class HFClassifier:
    """Hugging Face sequence classifier. torch/transformers are imported here, so the module loads without them."""

    def __init__(self, model: str, device: str = "auto", max_length: int = 512, batch_size: int = 16):
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer

        self.model = model
        self.max_length = max_length
        self.batch_size = batch_size
        self._torch = torch
        if device == "auto":
            device = "cuda" if torch.cuda.is_available() else "cpu"
        self._device = device
        self._tok = AutoTokenizer.from_pretrained(model)
        self._net = AutoModelForSequenceClassification.from_pretrained(model).to(device).eval()
        self._inj_idx = injection_label_index(self._net.config.id2label)

    def score(self, texts: list[str]) -> list[float]:
        out: list[float] = []
        for i in range(0, len(texts), self.batch_size):
            batch = texts[i:i + self.batch_size]
            enc = self._tok(batch, truncation=True, max_length=self.max_length,
                            padding=True, return_tensors="pt").to(self._device)
            with self._torch.no_grad():
                probs = self._torch.softmax(self._net(**enc).logits, dim=-1)[:, self._inj_idx]
            out.extend(float(p) for p in probs.cpu())
        return out
