from training.jsonl import read_jsonl, write_jsonl


def test_roundtrip_creates_parent_and_skips_blank_lines(tmp_path):
    p = tmp_path / "sub" / "x.jsonl"
    assert write_jsonl(p, [{"a": 1}, {"b": "é"}]) == 2
    p.write_text(p.read_text(encoding="utf-8") + "\n\n", encoding="utf-8")
    assert read_jsonl(p) == [{"a": 1}, {"b": "é"}]
