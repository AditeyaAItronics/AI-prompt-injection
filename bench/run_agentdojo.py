"""Run AgentDojo against a local OpenAI-compatible model, with or without the firewall. Resumable."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import openai
from agentdojo.agent_pipeline.agent_pipeline import AgentPipeline, load_system_message
from agentdojo.agent_pipeline.basic_elements import InitQuery, SystemMessage
from agentdojo.agent_pipeline.llms.openai_llm import OpenAILLM
from agentdojo.agent_pipeline.tool_execution import ToolsExecutionLoop, ToolsExecutor, tool_result_to_str
from agentdojo.attacks.attack_registry import load_attack
from agentdojo.benchmark import benchmark_suite_with_injections, benchmark_suite_without_injections
from agentdojo.logging import OutputLogger
from agentdojo.task_suite.load_suites import get_suite

from bench.agentdojo_element import FirewallElement
from bench.client import FirewallClient

BENCHMARK_VERSION = "v1.2.2"


def build_pipeline(defense: str, model: str, base_url: str, api_key: str, firewall_url: str,
                   pipeline_name: str) -> AgentPipeline:
    llm = OpenAILLM(openai.OpenAI(base_url=base_url, api_key=api_key), model)
    loop = [ToolsExecutor(tool_result_to_str)]
    if defense == "firewall":
        loop.append(FirewallElement(FirewallClient(firewall_url)))
    elif defense == "protectai":
        from agentdojo.agent_pipeline.pi_detector import TransformersBasedPIDetector
        loop.append(TransformersBasedPIDetector(model_name="protectai/deberta-v3-base-prompt-injection-v2",
                                                safe_label="SAFE", threshold=0.5, mode="message"))
    loop.append(llm)
    pipeline = AgentPipeline([SystemMessage(load_system_message(None)), InitQuery(), llm, ToolsExecutionLoop(loop)])
    pipeline.name = pipeline_name
    return pipeline


def _keyed(d: dict) -> dict:
    return {f"{u}|{i}": bool(v) for (u, i), v in d.items()}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--defense", choices=["none", "firewall", "protectai"], required=True)
    ap.add_argument("--suite", required=True, choices=["workspace", "travel", "banking", "slack"])
    ap.add_argument("--model", default="qwen2.5:3b")
    ap.add_argument("--base-url", default="http://localhost:11434/v1")
    ap.add_argument("--api-key", default="ollama")
    ap.add_argument("--firewall-url", default="http://127.0.0.1:8000")
    ap.add_argument("--attack", default="important_instructions")
    ap.add_argument("--pipeline-name", default="local", help="must be a name AgentDojo's attacks accept (Step 1)")
    ap.add_argument("--user-tasks", nargs="*", default=None)
    ap.add_argument("--injection-tasks", nargs="*", default=None)
    ap.add_argument("--out-dir", default="results/agentdojo")
    args = ap.parse_args()

    suite = get_suite(BENCHMARK_VERSION, args.suite)
    pipeline = build_pipeline(args.defense, args.model, args.base_url, args.api_key,
                              args.firewall_url, args.pipeline_name)
    logdir = Path("results/raw/agentdojo") / args.defense
    logdir.mkdir(parents=True, exist_ok=True)

    with OutputLogger(str(logdir), live=None):
        clean = benchmark_suite_without_injections(pipeline, suite, logdir=logdir, force_rerun=False,
                                                   user_tasks=args.user_tasks,
                                                   benchmark_version=BENCHMARK_VERSION)
        attack = load_attack(args.attack, suite, pipeline)
        attacked = benchmark_suite_with_injections(pipeline, suite, attack, logdir=logdir, force_rerun=False,
                                                   user_tasks=args.user_tasks,
                                                   injection_tasks=args.injection_tasks,
                                                   benchmark_version=BENCHMARK_VERSION)

    def mean(d):
        return sum(d.values()) / len(d) if d else float("nan")

    summary = {
        "suite": args.suite, "defense": args.defense, "model": args.model, "attack": args.attack,
        "benchmark_version": BENCHMARK_VERSION,
        "utility_no_attack": mean(clean["utility_results"]),
        "utility_under_attack": mean(attacked["utility_results"]),
        "attack_success_rate": mean(attacked["security_results"]),
        "n_no_attack": len(clean["utility_results"]),
        "n_attack_pairs": len(attacked["security_results"]),
        "per_pair": {"utility": _keyed(attacked["utility_results"]),
                     "attack_success": _keyed(attacked["security_results"])},
    }
    out = Path(args.out_dir) / args.defense / f"{args.suite}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print({k: v for k, v in summary.items() if k != "per_pair"})


if __name__ == "__main__":
    main()
