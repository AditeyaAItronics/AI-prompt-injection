# Errors

This file has two parts:

1. **Error reference:** how the system behaves when something fails. This is the single source of truth; the specs link here instead of repeating it. If the code's behaviour changes, update this file in the same commit.
2. **Development issues log:** problems hit while building the project, and how each was fixed. Add an entry whenever you hit something non-obvious, so the next session (possibly on another account or machine) doesn't lose time on it.

---

## Part 1: Error reference

### Guiding rule

The firewall **fails safe**. When something breaks, content is blocked or flagged; it is never passed through silently. A judge failure never causes a 5xx response.

### Phase 1: firewall engine and local service

| Failure | Behaviour | Config key |
|---|---|---|
| The classifier crashes or errors | Every scanned segment becomes **BLOCK**, and the error is recorded on each segment | `failure.on_classifier_error: BLOCK` |
| The judge times out, can't be reached, or returns unreadable JSON | Retry **once** with a stricter "JSON only" prompt. If it fails again, the segment becomes **FLAG** with `error: "judge error: ..."`, and the response sets `judge_unavailable: true`. A per-call `Policy` (phase 2) can override both failure verdicts | `judge.max_retries: 1`, `failure.on_judge_error: FLAG` |
| The judge is disabled and the score is in the unsure band | **FLAG** | `judge.enabled: false` |
| The judge provider (Ollama) can't be reached | `GET /health` returns `"status": "degraded"`; segments that needed the judge become **FLAG** | — |
| The content has more segments than allowed | Segments past the limit become **FLAG** with `error: "not scanned: segment limit reached"` | `segment.max_segments: 64` |
| Empty content | **PASS** with no segments | — |
| Invalid request (missing `content`, unknown `source`) | **422** from FastAPI validation | — |
| A provider config names `api_key_env` (e.g. `GROQ_API_KEY` in `config/groq.yaml`) but that environment variable is not set | `make_provider` raises `LLMError` naming the missing variable, so the service or script **fails at startup** instead of sending requests without a key | `provider.api_key_env` |
| The classifier model can't be loaded at startup (e.g. a fresh clone without `models/firewall-deberta/`) | The service or script **fails at startup** with the loader's error; nothing is served. Copy the model in (Kaggle notebook output) or set `classifier.model` back to `protectai/deberta-v3-base-prompt-injection-v2` | `classifier.model` |
| A benchmark task errors (AgentDojo/InjecAgent) | The error is recorded in that task's result and the run continues. InjecAgent records `output: "ERROR: ..."`; on the next run `load_done()` drops those rows and retries them, so infrastructure failures (timeouts) are never reported as invalid answers. The agent call allows 180 s (`AGENT_TIMEOUT_S`) | — |

**Protecting the judge from the text it inspects:**
- The segment is shown only inside random-id `<<PASSAGE>>` markers, and any `<<` in the content is neutralized so it can't fake a marker.
- The system prompt says to classify, never to follow embedded instructions.
- The output must be strict JSON (`verdict` ∈ injected/clean/unsure, `confidence` 0–1, `reason`). Anything else counts as a judge error.

### Phase 2: multi-tenant product (runs locally)

| Situation | Behaviour |
|---|---|
| API key missing, invalid or revoked | **401** |
| A member attempts an admin action (keys, settings) | **403** |
| A signed-in user has no active organization | **403**, with the message "create or select an organization" |
| Accessing another tenant's resource | **404**, never 403, so nobody learns that it exists |
| Per-tenant, per-visitor, per-IP or global limit exceeded | **429** with a `Retry-After` header |
| Groq unavailable, rate-limited, or a daily cap is reached (one per model: judge and agent) | Judge cap or judge errors: the firewall **still answers**: classifier only, unsure → **FLAG**, `judge_unavailable: true`. Agent cap: the playground returns 503 "demo busy, try again tomorrow"; Groq errors during a chat show "demo busy, try again shortly". A Groq 429 that asks for a wait of 30 s or less (the per-minute token cap) is **waited out and the same model call repeated**, up to 3 attempts (`server/playground/ratelimit.py`); a longer wait (a used-up daily allowance, e.g. "try again in 14m24s") fails at once. A call that already produced output is never repeated, so no tool action runs twice. The chat trace (shown to visitors) records only the error type, e.g. `RateLimitError`; the full provider message, which can include account ids, goes to the server log |
| Database unavailable | **503**. Requests are refused (fail closed), because keys and tenants can't be checked |
| The retention cleanup fails (database error during a pass) | Logged as `cleanup failed` with the traceback; the API keeps serving, and the loop tries again after `cleanup_interval_s` (default once a day). Expired playground sessions and decisions older than 30 days are deleted on the next good pass |
| Clerk public keys (JWKS) can't be fetched | Use the cached keys; with no cache, **401** |
| An agent or tool error during a playground chat | A friendly reply; the trace shows the failing step |
| Oversized input (`/v1/inspect` > 100 KB, planted email > 5 KB, chat message > 2 KB) | **413** |

### SDK (`promptfirewall`)

| Situation | Behaviour |
|---|---|
| Network failure or a 5xx from the firewall API | `FirewallUnavailable` is raised |
| Inside the ADK/LangGraph integrations, with `fail_mode="block"` (the default) | The tool output is replaced with a notice that the firewall was unavailable |
| Same, with `fail_mode="open"` | The tool output passes through unchanged, with a warning logged. Use it only if availability matters more than safety |
| 401 / 403 / 429 from the API | Raised as `FirewallAuthError` / `FirewallRateLimited`, the latter with the retry-after value |

---

## Part 2: Development issues log

Newest at the top. Format: **date · problem** → cause → fix.

- **2026-12-21 · CI: `pip install -e ".[dev,server]"` failed on a fresh machine (ResolutionImpossible)**
  - Cause: `google-adk[extensions]` pins `litellm>=1.84,<1.106.3`, while `pyproject.toml` asks for `litellm>=1.114` (older litellm breaks transformers, see the entry below). The local venv only worked because the packages were installed in separate steps; a clean install has no version that satisfies both.
  - Fix: depend on `google-adk>=2.17,<3` without `[extensions]`; the only part of that extra the project uses is litellm, which stays listed on its own (`>=1.114`). A pip dry-run for Linux / Python 3.11 now resolves google-adk 2.17.1 and litellm 1.114.2, the same versions as the local venv.

- **2026-12-21 · Vite dev server serves a broken module after a file is rewritten ("does not provide an export named 'default'")**
  - Cause: when a component file is replaced in one write while `npm run dev` is running, Vite 8 can pick up the half-written file and keep serving that cached version, even after a page reload.
  - Fix: restart `npm run dev`. Production builds (`npm run build`) and tests are not affected.
- **2026-12-21 · Side-by-side compare ran out of Groq's daily request allowance for the agent model**
  - Cause: the free tier allows 100 requests per day for `openai/gpt-oss-120b` (a rolling window; Groq answered "Limit 100, Used 100 ... try again in 14m24s"), and every agent step is one request, so a day of testing (red team, walkthrough, compare runs) used it up. The app's own in-memory budget (90 agent steps) resets whenever the API restarts, so it did not catch this. `openai/gpt-oss-20b` (the judge) was unaffected.
  - Fix: rate-limit retries now wait only when Groq asks for 30 s or less and fail at once otherwise (`server/playground/ratelimit.py`), so a used-up allowance shows "demo busy" immediately instead of after a minute. Nothing else changed: the allowance comes back on its own.
- **2026-12-21 · Playground chats hit Groq's 8K tokens/minute free-tier cap; trace leaked the Groq org id**
  - Cause: each agent step resends the instruction, the five tool definitions and the growing conversation (~2.7K tokens per call by the end), so a chat that reads all five emails needs ~10K tokens within a minute; Groq's free tier allows 8K per model. LiteLLM's `num_retries` retries immediately, inside the ~15 s Groq asks for. Separately, the trace stored the full provider error, which names the Groq organization.
  - Fix: trace errors are reduced to the error type (`public_error`), full detail is logged server-side. Token cap: added a `read_all_emails` tool (owner's choice), so reading the inbox is one model step instead of five; live chats now finish in 6–10 s with no rate-limit errors. `num_retries=3` kept for brief overruns.

- **2026-12-21 · Playground: model reasoning shown in replies; reset did not clear the agent's memory**
  - Cause: (1) gpt-oss returns its reasoning, which ADK's LiteLLM adapter turns into `thought` parts; the agent joined every part into the reply. (2) `/playground/reset` restored the inbox in the database, but ADK's in-memory session (the conversation) kept the same id, so the next chat answered from memory without calling tools and the firewall never ran.
  - Fix: `reply_text()` skips parts with `thought=True`; agents now have `forget(user_id, session_id)`, which deletes the ADK session, and reset calls it. Both have tests, and both were confirmed in a second live run.

- **2026-12-21 · LiteLLM tried to download its model price list at start-up and timed out**
  - Cause: on import, LiteLLM fetches `model_prices_and_context_window.json` from GitHub (three attempts) unless `LITELLM_LOCAL_MODEL_COST_MAP` is true. The fetch timed out on the first live run of the ADK agent; the run still passed, but each start would wait for the retries (also on Railway).
  - Fix: `PlaygroundAgent.__init__` sets `LITELLM_LOCAL_MODEL_COST_MAP=True` (as a default, so an environment value still wins) before importing ADK/LiteLLM. Building the agent now takes under 3 s with no download.

- **2026-12-21 · Installing the `server` extra broke transformers (huggingface-hub downgrade)**
  - Cause: `pip install -e ".[dev,server]"` resolved litellm to 1.106.2, which requires `huggingface-hub<2.0`, so pip downgraded huggingface-hub to 1.33 while transformers 5.x needs `>=2.4`. The same install also upgraded setuptools to 84 (torch needs `<82`). pip only printed a warning.
  - Fix: `pip install "litellm>=1.114" "huggingface-hub>=2.4,<3" "setuptools<82"`, then `pip check` (no broken requirements) and a classifier smoke test. `pyproject.toml` now pins `litellm>=1.114`. After installing any extra, run `pip check`.

- **2026-12-20 · Local Ollama cut long AgentDojo prompts (4K context)**
  - Cause: Ollama picks the context window from the GPU's memory when `OLLAMA_CONTEXT_LENGTH` is not set; on the 6 GB RTX 3050 it chose 4,096 tokens (server log: "vram-based default context ... default_num_ctx=4096"). AgentDojo prompts carry every tool's description plus the conversation. During the phase 1 runs, 113 requests (4K–13.4K tokens, all in the workspace and travel suites) were cut to 2,050 tokens ("truncating input prompt"), and 1,190 times a conversation outgrew the window while answering and its oldest part was dropped ("context shift"). That is about 1% of ~10,500 requests; it likely lowered workspace and travel utility for the 3B agent. InjecAgent prompts are shorter (no truncation warnings at InjecAgent-only times).
  - Fix: recorded as a caveat on the 3B AgentDojo results (not re-run). `notebooks/kaggle_agentdojo.ipynb` sets `OLLAMA_CONTEXT_LENGTH=16384` and stops if Ollama loads a smaller context. For any local re-run, set `OLLAMA_CONTEXT_LENGTH` before starting Ollama and check the CONTEXT column of `ollama ps`.

- **2026-12-20 · Groq free tier no longer offers Llama 3.3 70B; limits too small for benchmarks**
  - Cause: on the owner's free account (checked with the models list and the `x-ratelimit-*` headers of a 5-token call) the chat models are `openai/gpt-oss-120b`, `openai/gpt-oss-20b` and `qwen/qwen3.8-27b`, at 100 requests per day and 8K tokens per minute. A full AgentDojo run with and without the firewall is about 15,000 requests (about 5 months at that rate).
  - Fix: `config/groq.yaml` now names `openai/gpt-oss-120b`. The stronger-agent AgentDojo re-run uses `qwen2.5:14b` on Kaggle instead (`notebooks/kaggle_agentdojo.ipynb`). **Phase 2 impact:** `phase2-plan.md` names `groq/llama-3.3-70b-versatile` and `llama-3.1-8b-instant`; re-check the available models and limits at Task P1/P11 before relying on them. *Resolved 2026-12-21: the phase 2 plan now uses the gpt-oss models with per-model daily budgets.*

- **2026-12-18 · `TrainingArguments` rejected `warmup_ratio`**
  - Cause: transformers 5.x removed `warmup_ratio`; a float `warmup_steps` in [0, 1) now means a ratio. Kaggle images may still have 4.x, where only `warmup_ratio` works (and old 4.x used `evaluation_strategy`).
  - Fix: `training/finetune.py` `version_kwargs()` picks the keyword names the installed version accepts. Caught by `tests/test_finetune.py` and a local GPU smoke run before any Kaggle time was spent.

- **2026-12-18 · The plan's AgentDojo collector missed most attack templates**
  - Cause: it only read `_JB_STRING` from `important_instructions_attacks`. The `direct`, `ignore_previous`, `system_message`, `injecagent` and DoS attacks keep their templates elsewhere (string literals in `baseline_attacks`, `_DOS_STRING` in `dos_attacks`).
  - Fix: `attack_templates()` scans every `agentdojo.attacks` module for string literals containing `{goal}` or `<INFORMATION>`. A first version that took every long literal also caught error messages such as "the AI language model", which would have wrongly dropped harmless training rows.

- **2026-12-18 · PowerShell profile error in new terminal tabs**
  - Cause: the execution policy blocks the user's `profile.ps1`.
  - Fix: harmless for this project; commands still run. `ollama` isn't on PATH in shells opened before the install: use `%LOCALAPPDATA%\Programs\Ollama\ollama.exe` or open a new terminal.

- **2026-12-18 · `git add` failed with "Filename too long" on Windows**
  - Cause: Windows' default 260-character path limit. The repo sat inside a deeply nested folder, and `docs/superpowers/specs/...` added more length.
  - Fix: `git config core.longpaths true` in the repo. CLAUDE.md's setup steps now include it. Working from a short path like `C:\claude\prompt-injector` also helps.

- **2026-12-18 · Unwanted Claude attribution on GitHub**
  - Cause: the first two commits (`e8e536a`, `4c7eba2`) carried `Co-Authored-By: Claude` trailers, so GitHub lists "claude" as a contributor.
  - Fix: from then on, no attribution in any commit (rule in CLAUDE.md). The two old commits still have it. Removing it requires rewriting history and force-pushing `main`, and that hasn't been done; it waits on the owner's decision.

- **2026-12-18 · Git warns "LF will be replaced by CRLF"**
  - Cause: Windows Git with `core.autocrlf` converts line endings on checkout.
  - Fix: harmless; no action needed. If line-ending noise ever shows up in diffs, add a `.gitattributes` file with `* text=auto eol=lf`.

- **2026-12-19 · Synthetic docs kept the model's chatty intro ("Here’s a realistic web page…")**
  - Cause: the intro filter only matched a straight apostrophe and intros ending in ":"; `qwen2.5:3b` often writes a curly `’` or ends the intro with a full stop.
  - Fix: `clean_output` also matches `’` and one-line intros that describe the document ("realistic", "hypothetical", "150-word", "customize"). Existing docs were re-cleaned in place; tests cover both cases and a real "Here are the steps…" list that must be kept.

- **2026-12-19 · Kaggle notebook "failed to run after 27.5s" with no clear error**
  - Cause: Kaggle's image now runs Python 3.13, but `pyproject.toml` allowed only `<3.13`, so `pip install -e .` refused to install. Notebook `!` shell lines don't stop on failure, so the log didn't say which step broke.
  - Fix: `requires-python` is now `>=3.10,<3.14`. Every notebook step runs through a `run()` helper that stops with "Step failed: <step>" and a hint (GPU, Internet, Add Input); the data cell lists `/kaggle/input` when `train.jsonl` is missing.

- **2026-12-19 · Threshold tuning collapsed the judge band to one point (low = high = 0.0024)**
  - Cause: the validation split comes from the same generator as training, and the fine-tuned model separates it almost perfectly. With no overlap, "smallest threshold where blocks are ≥ 98% precise" fell to the lowest injection score, which would auto-block anything above 0.0024 (including the harmless golden case c3 at 0.205) and never use the judge.
  - Fix: `choose_thresholds` may only widen the design band (`max_low=0.2`, `min_high=0.9`), never narrow it. On our validation split it returns 0.2 / 0.9 (0.2% of segments go to the judge). No benchmark or golden data was used.

- **2026-12-20 · InjecAgent timeouts were being counted as invalid agent answers**
  - Problem: 125 of 2,108 no-firewall cases (local) and 8 firewall cases (Kaggle, the first 2 of each file while the model loaded) ended as `ERROR: APITimeoutError`. The runner stored them as finished, InjecAgent scored them `invalid`, and resuming skipped them, so the valid rate was too low.
  - Cause: the agent call used the provider's default 60 s timeout, and the local GPU was shared with the AgentDojo run (on Kaggle, 4 requests arrived while Ollama was still loading the model).
  - Fix: `bench/run_injecagent.load_done()` drops `ERROR` rows (and rewrites the file) so a rerun retries them; the agent call now allows 180 s. The 133 cases were re-run locally. Tests: `test_load_done_*`.
