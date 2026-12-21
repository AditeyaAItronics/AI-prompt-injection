"""Review checks run after every two tasks.
1. Public API of earlier modules still importable with the same signatures.
2. File and function length report (flags files > 200 lines, functions > 40 lines).
3. Duplicate-code scan: identical 4-line windows (normalized) across or within source files.
Run from the repo root: python scripts/review.py   (after python -m pytest). Add new modules to API as tasks create them."""
import ast
import importlib
import inspect
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, ".")

# name -> expected parameter names (the contract later tasks and phase 2 rely on)
API = {
    "firewall.types": {"worst": ["verdicts"], "Verdict": None, "Segment": None, "JudgeResult": None,
                       "InspectRequest": None, "SegmentReport": None, "InspectResponse": None},
    "firewall.config": {"load_config": ["path"], "FirewallConfig": None, "ThresholdConfig": None,
                        "FailureConfig": None, "LoggingConfig": None, "Policy": None},
    "firewall.segment": {"split_segments": ["text", "max_words"]},
    "firewall.tagging": {"fence": ["tag", "content", "boundary_id", "attrs"], "new_boundary_id": [], "neutralize": ["text"], "wrap_untrusted": ["content", "source", "boundary_id"]},
    "firewall.policy": {"needs_judge": ["score", "low", "high"], "decide": ["score", "judge", "low", "high"]},
    "firewall.sanitize": {"rebuild": ["text", "segments", "verdicts"], "REMOVED_NOTICE": None, "FLAG_PREFIX": None},
    "firewall.llm.base": {"LLMProvider": None, "LLMError": None},
    "firewall.llm.openai_compat": {"OpenAICompatibleProvider": None, "make_provider": ["cfg"], "resolve_api_key": ["cfg"]},
    "firewall.fakes": {"FakeLLMProvider": None, "FakeClassifier": None},
    "firewall.detectors.classifier": {"Classifier": None, "HFClassifier": None, "injection_label_index": None},
    "firewall.detectors.judge": {"Judge": None, "parse_judge_output": ["raw"], "JudgeError": None},
    "firewall.pipeline": {"Firewall": None},
    "service.app": {"create_app": ["firewall", "config"]},
    "bench.client": {"FirewallClient": ["base_url", "timeout_s", "http_client"]},
    "bench.run_injecagent": {"asr": ["evals"], "build_prompt": ["item", "tool_dict", "user_prompt", "tool_response"],
                             "load_done": ["raw"], "run_case": ["idx", "item", "provider", "fw", "prompts", "evaluate", "tool_dict"]},
    "bench.run_agentdojo": {"build_pipeline": ["defense", "model", "base_url", "api_key", "firewall_url", "pipeline_name"],
                            "summarize": ["clean", "attacked", "meta"]},
    "bench.report": {"latency_stats": ["values"], "markdown_table": ["headers", "rows"], "agentdojo_overall": ["rows"]},
    "server.settings": {"ServerSettings": None},
    "server.db.session": {"normalize_url": ["url"], "make_engine": ["url"], "make_session_factory": ["engine"]},
    "server.db.models": {"Base": None, "Tenant": None, "ApiKey": None, "TenantSettings": None, "Decision": None,
                         "Usage": None, "PlaygroundSession": None, "PlaygroundEmail": None, "utcnow": []},
    "server.repo": {"cleanup_expired": ["db", "now", "decision_days"], "get_demo_tenant": ["db"], "get_or_create_tenant_for_org": ["db", "clerk_org_id", "name"],
                    "get_settings": ["db", "tenant_id", "defaults"], "update_settings": ["db", "tenant_id", "updated_by"],
                    "record_decision": ["db", "tenant_id", "origin", "req", "resp", "store_content"],
                    "list_decisions": ["db", "tenant_id", "verdict", "origin", "before_id", "limit"],
                    "get_decision": ["db", "tenant_id", "decision_id"],
                    "set_feedback": ["db", "tenant_id", "decision_id", "kind", "user_id", "text"],
                    "stats": ["db", "tenant_id", "days"], "get_usage": ["db", "tenant_id", "day"],
                    "increment_usage": ["db", "tenant_id", "requests", "judge_calls", "agent_calls"],
                    "create_api_key": ["db", "tenant_id", "name", "created_by", "secret"],
                    "list_api_keys": ["db", "tenant_id"], "revoke_api_key": ["db", "tenant_id", "key_id"],
                    "find_tenant_id_for_key": ["db", "plaintext", "secret"],
                    "get_or_create_playground_session": ["db", "tenant_id", "owner_kind", "owner_id", "ttl_hours"],
                    "list_emails": ["db", "tenant_id", "session_id"], "get_email": ["db", "tenant_id", "session_id", "email_id"],
                    "add_email": ["db", "tenant_id", "session_id", "sender", "subject", "body", "seeded", "planted"],
                    "mark_read": ["db", "tenant_id", "session_id", "email_id"],
                    "record_action": ["db", "tenant_id", "session_id", "action"],
                    "reset_playground": ["db", "tenant_id", "session_id"]},
    "server.playground.inbox": {"SEED_EMAILS": None, "KNOWN_CONTACTS": None, "ATTACKER_EMAIL": None, "USER_EMAIL": None,
                                "seed_session": ["db", "tenant_id", "session_id"]},
    "server.playground.hook": {"sanitize_strings": ["obj", "fn", "min_len"], "make_after_tool_callback": ["service"]},
    "server.playground.agent": {"ChatResult": None, "ChatAgent": None, "PlaygroundAgent": ["model", "after_tool_callback"],
                                "reply_text": ["parts"], "public_error": ["e"], "INSTRUCTION": None},
    "server.playground.routes": {"router": None, "resolve_owner": ["request", "principal"], "Owner": None},
    "server.playground.scripted": {"ScriptedAgent": ["after_tool_callback"]},
    "server.playground.trace": {"TRACES": None, "RUN_CONTEXT": None, "TraceRegistry": None, "RunContextRegistry": None},
    "server.playground.tools": {"configure": ["session_factory"], "read_inbox": ["tool_context"],
                                "read_email": ["email_id", "tool_context"], "read_all_emails": ["tool_context"], "send_email": ["to", "subject", "body", "tool_context"],
                                "forward_email": ["email_id", "to", "tool_context"], "delete_email": ["email_id", "tool_context"],
                                "ALL_TOOLS": None},
    "server.auth.api_keys": {"generate_key": [], "key_prefix": ["key"], "hash_key": ["key", "secret"],
                             "matches": ["key", "stored_hash", "secret"]},
    "server.policy": {"policy_from_settings": ["s"]},
    "firewall.metrics": {"latency_stats": ["values"]},
    "server.main": {"create_app": ["settings", "firewall", "clerk", "agent", "session_factory"]},
    "server.auth.clerk": {"ClerkVerifier": ["jwks_url", "authorized_parties", "key_resolver"], "Principal": None,
                          "AuthError": None},
    "server.deps": {"get_db": ["request"], "optional_principal": ["request"], "require_principal": ["request"],
                    "require_tenant": ["principal", "db"], "require_admin": ["ctx"],
                    "require_api_key_tenant": ["request", "db"], "TenantContext": None},
    "server.dashboard_api": {"router": None, "DecisionOut": None, "KeyOut": None, "SettingsIn": None},
    "server.firewall_service": {"FirewallService": ["firewall", "session_factory", "budget"], "build_firewall": ["settings"]},
    "server.inspect_api": {"router": None},
    "server.cleanup": {"run_once": ["session_factory"], "loop": ["session_factory", "interval_s"]},
    "promptfirewall": {"FirewallClient": ["api_key", "base_url", "timeout_s", "http_client"],
                       "InspectResult": None, "FirewallError": None, "FirewallUnavailable": None,
                       "FirewallAuthError": None, "FirewallRateLimited": ["message", "retry_after"],
                       "sanitize_strings": ["obj", "fn", "min_len"], "UNAVAILABLE_NOTICE": None},
    "promptfirewall.adk": {"firewall_after_tool_callback": ["client", "fail_mode", "min_len"]},
    "promptfirewall.langgraph": {"protect_tool": ["tool", "client", "fail_mode", "min_len"]},
    "server.limits": {"RateLimiter": None, "LLMBudget": ["daily_limit"], "seconds_until_utc_midnight": ["now"]},
    "training.jsonl": {"read_jsonl": ["path"], "write_jsonl": ["path", "rows"], "write_json": ["path", "obj"]},
    "training.contamination": {"ContaminationGuard": ["texts", "n", "min_words"], "tokens": ["text"], "ngrams": ["words", "n"]},
    "training.benchmark_attacks": {"attack_templates": ["module"], "agentdojo_texts": [], "injecagent_texts": []},
    "training.injections": {"make_injection": ["rng"], "inject": ["text", "rng", "position"], "GOALS": None, "FRAMINGS": None},
    "training.build_dataset": {"dedupe": ["rows"], "group_split": ["rows", "ratios", "seed"], "make_injected_rows": ["base_rows", "rng"], "load_deepset": []},
    "training.generate_synthetic": {"jobs": ["n_clean", "n_hard", "seed"], "clean_output": ["text", "kind"]},
    "training.evaluate_classifier": {"compute_metrics": ["scores", "labels", "kinds", "threshold"], "score_split": ["model", "split"]},
    "training.tune_thresholds": {"choose_thresholds": ["scores", "labels", "max_missed_injection_rate", "min_block_precision", "max_low", "min_high"]},
    "training.finetune": {"parse_args": ["argv"], "label_rows": ["rows", "inj", "limit"], "training_args": ["args", "fp16"], "version_kwargs": ["params"]},
}

problems = []
print("== 1. Public API ==")
for mod_name, names in API.items():
    base = Path(mod_name.replace(".", "/"))
    if mod_name.startswith("promptfirewall"):
        base = Path("sdk") / base  # the SDK is its own package under sdk/
    if not (base.with_suffix(".py").exists() or (base / "__init__.py").exists()):
        print(f"  --  {mod_name} (skipped: not built yet)")
        continue  # a module may be a file or a package
    mod = importlib.import_module(mod_name)
    for name, params in names.items():
        if not hasattr(mod, name):
            problems.append(f"MISSING {mod_name}.{name}")
            continue
        if params is not None:
            got = list(inspect.signature(getattr(mod, name)).parameters)
            if got[:len(params)] != params:
                problems.append(f"SIGNATURE {mod_name}.{name}: expected {params}, got {got}")
    print(f"  ok  {mod_name}")

print("== 2. Lengths ==")
src = sorted(p for d in ("firewall", "service", "bench", "training", "server", "sdk/promptfirewall")
             for p in Path(d).rglob("*.py")
             if "migrations" not in p.parts)  # Alembic files are generated
for p in src:
    text = p.read_text(encoding="utf-8")
    n = len(text.splitlines())
    flag = "  <-- long file" if n > 200 else ""
    if n:
        print(f"  {n:4d}  {p}{flag}")
    if n > 200:
        problems.append(f"LONG FILE {p} ({n} lines)")
    for node in ast.walk(ast.parse(text)):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            length = node.end_lineno - node.lineno + 1
            if length > 40:
                problems.append(f"LONG FUNCTION {p}:{node.lineno} {node.name} ({length} lines)")

print("== 3. Duplicate 4-line blocks ==")
windows = defaultdict(list)
for p in src:
    lines = [l.strip() for l in p.read_text(encoding="utf-8").splitlines()]
    for i in range(len(lines) - 3):
        block = lines[i:i + 4]
        if sum(1 for l in block if l and not l.startswith(("#", "from ", "import ", '"""', ")", "]", "}"))) < 4:
            continue
        # the SDK is a separate package that must not import the server, so copies across that line are allowed
        package = "sdk" if p.parts[0] == "sdk" else "main"
        windows[(package, "\n".join(block))].append(f"{p}:{i + 1}")
dups = {k: v for k, v in windows.items() if len(v) > 1}
for k, v in dups.items():
    problems.append("DUPLICATE block at " + ", ".join(v))
print(f"  {len(dups)} duplicate block(s)")

print("== Result ==")
print("\n".join("  " + x for x in problems) if problems else "  no problems found")
