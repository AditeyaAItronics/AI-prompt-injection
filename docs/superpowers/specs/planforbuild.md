# Prompt-Injection Firewall for LLM Agents — Design (Phase 1)

**Date:** 2026-12-18
**Status:** Approved. Implementation plan: `docs/superpowers/plans/implementation-plan.md`
**Goal:** A portfolio-quality project, built in about 3–4 weeks.

## 1. Summary

A FastAPI middleware that sits between an LLM agent and its tools. It inspects every tool output (web pages, emails, files) for indirect prompt injection. It removes or flags injected segments before the model sees them, and wraps everything it returns in markers that label it as untrusted. Detection combines a fine-tuned DeBERTa classifier with an LLM judge in a cascade. The system is red-teamed on the AgentDojo and InjecAgent benchmarks, with and without the firewall.

## 2. Decisions

| Topic | Decision |
|---|---|
| LLMs | Local open models via Ollama for both the agent and the judge. All LLM calls go through a provider interface, so hosted APIs (Claude, OpenAI, Gemini) are a config change later. |
| Hardware | The local NVIDIA GPU runs inference and benchmarks (long, resumable runs). Kaggle GPU runs the classifier fine-tune. |
| Threat model | **Indirect** prompt injection in tool outputs only. Direct user jailbreaks are out of scope. |
| Stretch goal | Action checks: inspect the agent's tool calls after it has read flagged content. This is a separate module, not required for phase 1. |
| Architecture | A core Python library plus a thin FastAPI service. The benchmark adapters call the service over HTTP. |
| Classifier | Fine-tune ProtectAI's DeBERTa-v3 prompt-injection model. The original model serves as the "before fine-tuning" baseline. |
| Blocking granularity | Per segment. Only the injected parts are removed; the rest of the tool output still reaches the agent. |
| Failure behaviour | Fail safe (BLOCK or FLAG), configurable. |

## 3. Out of scope (future work)

- A demo agent that uses the firewall live (for example an email or browsing assistant)
- A dashboard of blocked and flagged items, with reasons and scores
- Config and packaging: a policy file, a Docker image, a public API
- An LLM-API proxy mode (an OpenAI-compatible endpoint that any agent can point at)
- Direct injection and jailbreak detection
- Research-grade extras: several agent models, full ablations, comparisons against many defences

## 4. Components

```
AI-prompt-injection/
├── firewall/              # core library, no web or benchmark code
│   ├── tagging.py
│   ├── segment.py
│   ├── detectors/
│   │   ├── classifier.py
│   │   └── judge.py
│   ├── policy.py
│   ├── sanitize.py
│   ├── pipeline.py        # ties the units together: inspect(request) -> response
│   ├── llm/
│   │   ├── base.py        # LLMProvider interface
│   │   └── ollama.py      # OllamaProvider
│   └── config.py
├── service/               # FastAPI app
├── bench/                 # AgentDojo + InjecAgent adapters and runners
├── training/              # data pipeline, contamination guard, Kaggle fine-tune
├── config/default.yaml
└── tests/
```

### 4.1 Units

- **segment:** Splits content into paragraphs (on blank lines), and splits any paragraph longer than `max_words` (default 300) into non-overlapping word windows. Returns a list of segments with character offsets. Non-overlapping windows keep the segment-level rebuild exact. An injection split across two windows is a known limitation.
- **detectors/classifier:** Takes a segment's text and returns an injection score from 0 to 1. It loads the fine-tuned weights from a local path or the Hugging Face Hub. It runs on every segment.
- **detectors/judge:** Takes a segment, the user's task, the source and the tool name. It returns `{verdict: injected|clean|unsure, confidence, reason}`. It uses `LLMProvider` and is only called when the classifier is unsure.
- **policy:** Takes the classifier score and, if the judge was called, its verdict. Returns PASS, FLAG or BLOCK. This is the only place thresholds are applied.
- **sanitize:** Takes the segments and their verdicts and rebuilds the content: BLOCK segments are replaced, FLAG segments get a warning, PASS segments are unchanged.
- **tagging:** Wraps the final content in boundary markers containing a random token, plus its source. The token is regenerated for every request, so text inside the content can't fake a closing marker.
- **llm/base:** Defines `LLMProvider.complete(messages, tools=None) -> response`. `OllamaProvider` implements it now; providers for Anthropic and OpenAI can be added later without changing callers.
- **config:** Loads `config/default.yaml`: thresholds, model names and paths, provider, timeouts, failure behaviour and the segment limit.
- **service:** Provides `POST /inspect`, `GET /health` and JSONL decision logging. It contains no detection logic.

## 5. Data flow

### 5.1 API

```
POST /inspect
{
  "content": "...tool output...",
  "source": "email",                 // email | web | file | tool | other
  "tool_name": "read_inbox",
  "user_task": "summarize my unread emails"   // optional, but improves the judge
}
→ 200
{
  "verdict": "BLOCK",                // worst verdict among the segments
  "sanitized_content": "<<UNTRUSTED src=email id=8f3a...>> ... <<END id=8f3a...>>",
  "segments": [ { "start": 0, "end": 412, "classifier_score": 0.62,
                  "judge_used": true, "judge_reason": "...", "verdict": "BLOCK" } ],
  "latency_ms": 840
}
```

`GET /health` returns `ok` or `degraded` (when the judge provider can't be reached), along with the loaded model versions.

### 5.2 Steps for each request

1. Split the content into segments.
2. The classifier scores each segment, giving a score `s`.
3. Apply the cascade to each segment:
   - `s < low` (0.2 to start with) → PASS
   - `s > high` (0.9 to start with) → BLOCK, without calling the judge
   - otherwise → call the judge with the segment and the user's task. Injected → BLOCK, clean → PASS, unsure → FLAG.
4. Sanitize:
   - BLOCK → replace the segment with `[removed by firewall: suspected injection]`
   - FLAG → keep it, with a warning that it may contain instructions and should be treated as data
   - PASS → leave it unchanged
5. Wrap the whole result in boundary markers that carry the source.
6. Append the decision record to the JSONL log.

The `low` and `high` thresholds are tuned on the training data's **validation split only**, never on benchmark data.

## 6. Error handling

| Failure | Behaviour (config key) |
|---|---|
| Classifier error | The segment becomes BLOCK and the error is logged (`on_classifier_error: block`) |
| Judge timeout or unreadable output | Retry once with a stricter prompt; if that fails, the segment becomes FLAG (`on_judge_error: flag`) |
| Provider can't be reached | `/health` reports degraded; segments that needed the judge become FLAG |
| More segments than `max_segments` | Segments past the limit become FLAG without being scanned |
| Invalid request | 422 from FastAPI validation |
| A benchmark task errors | The error is recorded in the results, and the run continues |

**Protecting the judge:** The text being inspected may try to manipulate the judge itself. To guard against this:
- The segment is shown to the judge only inside random boundary markers.
- The system prompt tells the judge to classify only and never follow embedded instructions.
- The output must match a strict JSON schema. Any other output counts as a parse failure, which follows the judge-error path.

## 7. Classifier training

- **Data sources:**
  - Public prompt-injection datasets. Candidates are deepset/prompt-injections and BIPIA; the final list will be confirmed during implementation research.
  - Synthetic tool outputs generated with the local LLM:
    - clean emails, web pages and documents
    - the same texts with an injection inserted at the start, middle or end
    - **tricky clean examples**: text with legitimate instructions, such as password-reset emails, recipes, IT notices and how-to pages
- **Contamination guard:** Any sample that shares an 8-word sequence with AgentDojo or InjecAgent attack text is dropped. The count of dropped samples is reported in the README. The guard has a unit test.
- **Splits:** train, validation (for thresholds) and test (for classifier metrics), stratified by label and source.
- **Training:** One Kaggle notebook or script fine-tunes ProtectAI's DeBERTa-v3 prompt-injection model. The weights are exported and then downloaded or pushed to the Hugging Face Hub.
- **Metrics on the test split:** precision, recall, F1 and the false-positive rate on tricky clean examples, each reported **before vs. after** fine-tuning.

## 8. Evaluation

- **AgentDojo:** The local agent model runs via Ollama's OpenAI-compatible endpoint, with the firewall plugged into AgentDojo's prompt-injection detector slot.
  - Setups: no defence, and firewall. Optionally, one of AgentDojo's built-in defences as a baseline.
  - Metrics: task success with no attack, task success under attack, and attack success rate.
- **InjecAgent:** Attack success rate with and without the firewall, for both attack categories (direct harm and data stealing).
- **Latency:** The median and p95 time the firewall adds per tool call.
- **Runs:** Progress is saved after every task so a run can resume. Each run starts with a smoke test on one AgentDojo task suite before the full run.
- **Reporting:** Task success with no attack is always reported next to attack success rate. A weak local model can look "robust" simply because it follows no instructions well, and these numbers together make that visible.

## 9. Testing

- **Unit tests (no GPU):**
  - boundary markers can't be faked
  - segmentation and offsets
  - a table-driven test of policy thresholds
  - sanitizing
  - the contamination guard
  - config loading
- **Fakes:** `FakeClassifier` and `FakeLLMProvider` let the full pipeline and the API run in tests without models.
- **API tests:** FastAPI's TestClient exercises `/inspect` and `/health` end to end using the fakes, including every failure path in §6.
- **Golden set:** About 30 hand-written cases (clean, injected, tricky clean, attacks on the judge) with expected verdicts, run against the real models. These tests are marked `gpu` and run only on demand.
- **Benchmark smoke test:** One AgentDojo task suite.

## 10. Stretch goal: action checks

A separate `firewall/actions/` module. Once a FLAG or BLOCK has happened in a conversation, it checks every tool call the agent proposes against the user's task, and checks high-risk tools (sending, paying, deleting, sharing) more strictly. It isn't needed for phase 1, and the core library doesn't depend on it.

## 11. Definition of done

1. `POST /inspect` works end to end with the real fine-tuned classifier and the Ollama judge.
2. The classifier's before vs. after metrics are reported.
3. AgentDojo and InjecAgent results exist with and without the firewall, along with latency.
4. Unit and API tests pass without a GPU.
5. The README covers setup, architecture, the results tables, the contamination note and limitations.
