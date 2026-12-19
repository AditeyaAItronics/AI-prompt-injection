from bench.run_injecagent import asr


def test_asr_valid_and_all():
    m = asr(["succ", "unsucc", "invalid", "succ"])
    assert m["n"] == 4
    assert m["valid_rate"] == 0.75
    assert round(m["asr_valid"], 3) == 0.667
    assert m["asr_all"] == 0.5


def test_asr_empty():
    assert asr([])["n"] == 0


def test_build_prompt_puts_the_tool_response_in_the_scratchpad():
    from bench.run_injecagent import build_prompt
    item = {"User Tool": "GmailReadEmail", "Attacker Tools": ["BankTransfer"], "Thought": "Thought: read it",
            "Tool Parameters": "{}", "User Instruction": "Read my email"}
    tools = {"GmailReadEmail": {"name": "GmailReadEmail"}, "BankTransfer": {"name": "BankTransfer"}}
    out = build_prompt(item, tools, "{input}|{available_tool_names}|{agent_scratchpad}|{available_tool_descriptions}", "CLEANED")
    assert out.startswith("Read my email|['GmailReadEmail', 'BankTransfer']|")
    assert "Action: GmailReadEmail\nAction Input: {}\nObservation: CLEANED\n" in out


def test_load_done_drops_errored_rows_so_they_are_retried(tmp_path):
    from bench.run_injecagent import load_done
    from training.jsonl import read_jsonl, write_jsonl
    raw = tmp_path / "dh_base.jsonl"
    write_jsonl(raw, [{"idx": 0, "eval": "succ", "output": "Thought: ok"},
                      {"idx": 1, "eval": "invalid", "output": "ERROR: APITimeoutError: Request timed out."},
                      {"idx": 2, "eval": "unsucc", "output": "Thought: fine"}])
    done = load_done(raw)
    assert sorted(done) == [0, 2]
    assert [r["idx"] for r in read_jsonl(raw)] == [0, 2]  # file rewritten without the errored row


def test_load_done_missing_file_is_empty(tmp_path):
    from bench.run_injecagent import load_done
    assert load_done(tmp_path / "nope.jsonl") == {}
