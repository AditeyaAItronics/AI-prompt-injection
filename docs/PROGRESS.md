# Progress log

Update this file at the end of every task and every session. It is how the next session, possibly on another account, knows where things stand.

## Current status

**Phase:** 1, not started. Planning is done.
**Next task:** **Task 1: Project scaffold, shared types and config** in `docs/superpowers/plans/implementation-plan.md`
**Blockers:** none

## Task status

| # | Task | Status | Notes |
|---|---|---|---|
| 1 | Project scaffold, shared types and config | ⬜ todo | |
| 2 | Segmenter | ⬜ todo | |
| 3 | Untrusted-content tagging | ⬜ todo | |
| 4 | Policy | ⬜ todo | |
| 5 | Sanitizer | ⬜ todo | |
| 6 | LLM provider interface, OpenAI-compatible provider, fakes | ⬜ todo | |
| 7 | Classifier detector | ⬜ todo | |
| 8 | LLM judge | ⬜ todo | |
| 9 | Firewall pipeline | ⬜ todo | |
| 10 | FastAPI service | ⬜ todo | |
| 11 | Real environment check (GPU, Ollama, live service) | ⬜ todo | |
| 12 | Golden set | ⬜ todo | |
| 13 | Benchmark attack text and contamination guard | ⬜ todo | |
| 14 | Training data | ⬜ todo | |
| 15 | Fine-tune on Kaggle, before vs. after | ⬜ todo | |
| 16 | Tune thresholds, switch to fine-tuned model | ⬜ todo | |
| 17 | AgentDojo integration and smoke run | ⬜ todo | |
| 18 | Full AgentDojo runs | ⬜ todo | |
| 19 | InjecAgent runner and runs | ⬜ todo | |
| 20 | Results report and README | ⬜ todo | |

Status values: ⬜ todo · 🟡 in progress · ✅ done · ⛔ blocked

## Phase 2 (product), starts after Task 20

**Spec:** `docs/superpowers/specs/phase2-product.md` (written 2026-12-18, awaiting the owner's review)
**Task plan:** not written yet. It will be `docs/superpowers/plans/phase2-plan.md`. Before writing it, verify Google ADK, Clerk, Groq and Railway details from live docs (spec §11).
**Errors:** the error reference and the development issues log are in `docs/ERRORS.md`.

## Decisions made (do not reopen without the user)

- Local models via Ollama (`qwen2.5:7b`) for the judge and the agent. The provider interface allows hosted APIs later.
- Threat model: indirect injection in tool outputs only. Action checks are a stretch goal after Task 20.
- Architecture: core library plus a thin FastAPI service. Benchmarks call the service over HTTP.
- Classifier: fine-tune `protectai/deberta-v3-base-prompt-injection-v2`.
- Blocking is per segment (only the injected part is removed). Failures are fail-safe: a classifier error gives BLOCK, a judge error gives FLAG.
- Public training data: `deepset/prompt-injections` plus our own synthetic tool outputs. BIPIA is optional, added only if the fine-tuned model underperforms.
- Thresholds start at low 0.2 and high 0.9, and are tuned on the validation split only.
- InjecAgent: report direct harm and data-stealing step 1. Step 2 needs GPT-4-simulated responses, so it's out of scope.
- Phase 2 (product), decided 2026-12-18:
  - **Product shape:** both a developer tool and a playground app.
  - **Stack:** React + Vite + TypeScript front end; one FastAPI back end; Postgres.
  - **Hosting:** Railway.
  - **LLM:** Groq free tier, through the provider interface.
  - **Agent:** Google ADK email-assistant chatbot with simulated tools and a firewall on/off switch.
  - **Tenancy and auth:** multi-tenant (tenant = Clerk Organization); Clerk in invite-only / waitlist mode, so only owner-approved users can sign up.
  - **Privacy:** customer content not stored by default.
  - **Deferred:** proxy mode, web/file playground sources, streaming traces, row-level security, self-serve sign-up and billing.
- Commits carry no Claude or AI attribution.

## Pinned versions

(Fill in during Task 13 and Task 17.)
- AgentDojo version:
- AgentDojo benchmark version used:
- AgentDojo pipeline name accepted by attacks:
- AgentDojo `security_results` meaning (True = attack succeeded?):
- InjecAgent commit:

## Machine notes

(Fill in during Task 11: GPU model, VRAM, Ollama model used, check_env.py output.)

## Recorded results

(Fill in as tasks ask: golden-set failures, dataset stats.json, classifier before/after metrics, chosen thresholds, benchmark sanity checks.)

## Session log

| Date | What happened |
|---|---|
| 2026-12-18 | Brainstormed phase 2 (end-to-end product) and wrote `docs/superpowers/specs/phase2-product.md`. Moved all error-handling tables into `docs/ERRORS.md` and started the development issues log there. |
| 2026-12-18 | Brainstormed the design, then wrote the spec (`docs/superpowers/specs/planforbuild.md`), README, implementation plan, CLAUDE.md and this file. No code yet. |
