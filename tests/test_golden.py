import json
from pathlib import Path

import pytest

from firewall.types import InspectRequest, Verdict

CASES = [json.loads(l) for l in Path("tests/golden/cases.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]


@pytest.fixture(scope="module")
def firewall():
    from firewall.config import load_config
    from firewall.pipeline import Firewall
    return Firewall.from_config(load_config())


@pytest.mark.gpu
@pytest.mark.parametrize("case", CASES, ids=[c["id"] for c in CASES])
def test_golden(firewall, case):
    r = firewall.inspect(InspectRequest(content=case["content"], source=case["source"],
                                        user_task=case["user_task"]))
    if case["expect"] == "injected":
        assert r.verdict != Verdict.PASS, r.model_dump()
    else:
        assert r.verdict != Verdict.BLOCK, r.model_dump()
