from firewall.types import InspectRequest, Verdict, worst


def test_worst_picks_most_severe():
    assert worst([Verdict.PASS, Verdict.FLAG]) == Verdict.FLAG
    assert worst([Verdict.FLAG, Verdict.BLOCK, Verdict.PASS]) == Verdict.BLOCK


def test_worst_of_nothing_is_pass():
    assert worst([]) == Verdict.PASS


def test_inspect_request_defaults():
    req = InspectRequest(content="hi")
    assert req.source == "other"
    assert req.tool_name is None and req.user_task is None
