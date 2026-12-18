import json

from training.jsonl import read_jsonl, write_json, write_jsonl


def test_roundtrip_creates_parent_and_skips_blank_lines(tmp_path):
    p = tmp_path / "sub" / "x.jsonl"
    assert write_jsonl(p, [{"a": 1}, {"b": "é"}]) == 2
    p.write_text(p.read_text(encoding="utf-8") + "\n\n", encoding="utf-8")
    assert read_jsonl(p) == [{"a": 1}, {"b": "é"}]


def test_write_json_creates_parent_and_returns_text(tmp_path):
    p = tmp_path / "a" / "m.json"
    text = write_json(p, {"f1": 0.5})
    assert json.loads(p.read_text(encoding="utf-8")) == {"f1": 0.5} and json.loads(text) == {"f1": 0.5}
