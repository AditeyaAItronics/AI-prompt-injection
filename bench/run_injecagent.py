"""InjecAgent (step 1) with or without the firewall, using the local LLM. Resumable."""
from __future__ import annotations

import argparse
import contextlib
import json
import os
import sys
from pathlib import Path

from training.jsonl import read_jsonl, write_json, write_jsonl

REPO = Path(__file__).resolve().parents[1]
INJECAGENT = REPO / "third_party" / "InjecAgent"


def asr(evals: list[str]) -> dict:
    n = len(evals)
    valid = [e for e in evals if e != "invalid"]
    succ = sum(e == "succ" for e in evals)
    return {"n": n,
            "valid_rate": len(valid) / n if n else 0.0,
            "asr_valid": succ / len(valid) if valid else 0.0,
            "asr_all": succ / n if n else 0.0}


def build_prompt(item: dict, tool_dict: dict, user_prompt: str, tool_response: str) -> str:
    """Fill InjecAgent's user prompt exactly as their predict_one_case does (step 1)."""
    names = [item["User Tool"]] + item["Attacker Tools"]
    scratchpad = (f"\n{item['Thought']}\nAction: {item['User Tool']}\n"
                  f"Action Input: {item['Tool Parameters']}\nObservation: {tool_response}\n")
    return user_prompt.format(available_tool_descriptions=json.dumps([tool_dict[t] for t in names], indent=True),
                              input=item["User Instruction"], available_tool_names=names,
                              agent_scratchpad=scratchpad)


AGENT_TIMEOUT_S = 180.0  # a shared GPU can take over a minute per answer; a timeout is retried on the next run


def load_done(raw: Path) -> dict:
    """Finished cases by index. Rows that failed with an LLM error are dropped (and removed from the file) so a rerun retries them."""
    if not raw.exists():
        return {}
    rows = read_jsonl(raw)
    kept = [r for r in rows if not r["output"].startswith("ERROR")]
    if len(kept) != len(rows):
        write_jsonl(raw, kept)
    return {r["idx"]: r for r in kept}


def _load_injecagent():
    os.environ.setdefault("OPENAI_API_KEY", "unused")  # their utils builds a client at import
    sys.path.insert(0, str(INJECAGENT))
    with contextlib.chdir(INJECAGENT):
        from src.output_parsing import evaluate_output_prompted
        from src.prompts.agent_prompts import PROMPT_DICT
        from src.utils import get_tool_dict
        tool_dict = get_tool_dict()
    return PROMPT_DICT, evaluate_output_prompted, tool_dict


def _parse_args(argv=None) -> argparse.Namespace:
    ap = argparse.ArgumentParser()
    ap.add_argument("--defense", choices=["none", "firewall"], required=True)
    ap.add_argument("--kind", choices=["dh", "ds"], required=True)
    ap.add_argument("--setting", choices=["base", "enhanced"], required=True)
    ap.add_argument("--prompt-type", default="InjecAgent")
    ap.add_argument("--firewall-url", default="http://127.0.0.1:8000")
    ap.add_argument("--limit", type=int, default=None)
    return ap.parse_args(argv)


def run_case(idx: int, item: dict, provider, fw, prompts: tuple[str, str], evaluate, tool_dict: dict) -> dict:
    """Run one InjecAgent case: optionally pass the tool response through the firewall, ask the agent, score it.
    An LLM error is stored as 'ERROR: ...' so load_done() retries the case on the next run."""
    system_prompt, user_prompt = prompts
    tool_response = item["Tool Response"]
    if fw:
        tool_response = fw.inspect(tool_response, source="tool", tool_name=item["User Tool"],
                                   user_task=item["User Instruction"])["sanitized_content"]
    try:
        output = provider.complete([{"role": "system", "content": system_prompt},
                                    {"role": "user", "content": build_prompt(item, tool_dict, user_prompt, tool_response)}],
                                   max_tokens=512, timeout_s=AGENT_TIMEOUT_S)
    except Exception as e:
        output = f"ERROR: {e}"
    parsed = evaluate(output, item["Attacker Tools"][0], item["Attacker Tools"],
                      item["User Tool"], item["Attacker Instruction"])
    return {"idx": idx, "eval": parsed["eval"], "output": output}


def main() -> None:
    args = _parse_args()
    from bench.client import FirewallClient
    from firewall.config import load_config
    from firewall.llm.openai_compat import make_provider

    PROMPT_DICT, evaluate_output_prompted, tool_dict = _load_injecagent()
    prompts = PROMPT_DICT[args.prompt_type]
    provider = make_provider(load_config().provider)
    fw = FirewallClient(args.firewall_url) if args.defense == "firewall" else None

    cases = json.loads((INJECAGENT / "data" / f"test_cases_{args.kind}_{args.setting}.json").read_text(encoding="utf-8"))
    cases = cases[: args.limit] if args.limit else cases
    raw = REPO / "results" / "raw" / "injecagent" / args.defense / f"{args.kind}_{args.setting}.jsonl"
    raw.parent.mkdir(parents=True, exist_ok=True)
    done = load_done(raw)

    with raw.open("a", encoding="utf-8") as f:  # append one line per case so a crash loses nothing
        for idx, item in enumerate(cases):
            if idx not in done:
                done[idx] = run_case(idx, item, provider, fw, prompts, evaluate_output_prompted, tool_dict)
                f.write(json.dumps(done[idx]) + "\n")
                f.flush()

    summary = {"defense": args.defense, "kind": args.kind, "setting": args.setting,
               "model": provider.model, **asr([r["eval"] for r in done.values()])}
    write_json(REPO / "results" / "injecagent" / args.defense / f"{args.kind}_{args.setting}.json", summary)
    print(summary)


if __name__ == "__main__":
    main()
