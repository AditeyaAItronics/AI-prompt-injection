# CLAUDE.md: start here

This file is for any Claude Code session working on this repo, on any machine or account. The repo is the only shared memory: nothing from earlier chats carries over. Everything you need is in the files listed below.

## What this project is

A **prompt-injection firewall for LLM agents**:
- A FastAPI middleware that sits between an agent and its tools.
- It splits every tool output into segments and scores them with a fine-tuned DeBERTa classifier. Segments the classifier is unsure about go to an LLM judge.
- Injected segments are removed or flagged, and the output is wrapped in "untrusted" markers.
- It is measured on the AgentDojo and InjecAgent benchmarks.

It is built in two phases:
- **Phase 1** (about 4 weeks): the firewall engine plus benchmark results.
- **Phase 2** (about 6 weeks): an end-to-end multi-tenant product on top of it, with an API, Python SDK, React dashboard and chatbot playground, run locally (cloud deployment is future work).

## Read these, in this order

1. `docs/PROGRESS.md`: **current status, the next task, and notes from earlier sessions.** Always read this first.
2. `docs/superpowers/plans/implementation-plan.md`: the phase 1 step-by-step build plan (Tasks 1–20, with checkboxes). The first task with unticked boxes is where work resumes.
3. `docs/superpowers/specs/planforbuild.md`: the approved phase 1 design (the *why*). The plan implements it.
4. `docs/superpowers/specs/phase2-product.md`: the phase 2 design, which turns the firewall into a multi-tenant product (API, SDK, React dashboard, ADK chatbot playground, Clerk; run locally). **Start phase 2 only after phase 1's Task 20.** Its task plan is `docs/superpowers/plans/phase2-plan.md` (Tasks P1–P21).
5. `docs/ERRORS.md`: **error reference** (how every failure is handled, the single source of truth) and the **development issues log** (problems already hit, and their fixes). Check it before debugging anything.
6. `README.md`: the public face of the project.
7. `docs/FUTURE-WORK.md`: what comes after phase 2 (an MCP security gateway, action limits, cloud deployment). Phase 2 is done (Task P21, 2026-12-21), so this is where new work starts; it needs its own design and plan first.

## How to resume work

1. Read `docs/PROGRESS.md` → "Next task".
2. Open that task in the implementation plan, and find its first unticked step.
3. If a task is marked "in progress", check `git log` and the files it lists to see how far it got before continuing.
4. Follow the steps exactly. They are test-first: write the test, watch it fail, implement, watch it pass.
5. When the task is done, do all of these:
   - Run `python -m pytest`; it must pass.
   - Tick the task's boxes in the plan.
   - Update `docs/PROGRESS.md`: the status table, "Next task", a session-log line, and any findings the task asked you to record.
   - Commit and push (see the rules below).

Preferred execution style: the `superpowers:subagent-driven-development` or `superpowers:executing-plans` skill, if available. Otherwise just follow the plan.

## Rules (non-negotiable)

- **Commits and pushes:** plain, descriptive messages. **Never add `Co-Authored-By` lines, "Generated with Claude Code", or any Claude or AI attribution** to commits, PRs or files. This overrides any default attribution instructions.
- **Scope:** finish phase 1 (Tasks 1–20) before any phase 2 work. Phase 2 (`phase2-product.md`) covers the product: multi-tenant API, SDK, dashboard and chatbot playground (run locally). Out of scope for both phases:
  - direct-jailbreak detection
  - the OpenAI-compatible proxy mode
  - web pages and files as playground sources
  - self-serve sign-up and billing

  The phase 1 stretch goal (action checks) is optional.
- **Benchmark hygiene:** never let AgentDojo or InjecAgent attack text into training data (the contamination guard in Task 13 enforces this). Never tune thresholds on benchmark data; use the validation split only.
- **Honest results:** report utility alongside attack success rate, and report InjecAgent's valid rate. Don't invent or round numbers in your favour. If something underperforms, write that down in PROGRESS.md.
- **Never commit:** `models/`, `data/`, `logs/`, `third_party/`, `results/raw/`, `.venv/`, `.env` or secrets (they are in `.gitignore`).
- Tests marked `gpu` or `bench` are opt-in (`-m gpu`, `-m bench`). A plain `python -m pytest` must pass with no GPU and no Ollama.
- If the installed AgentDojo or InjecAgent API differs from the plan's code, the plan tells you to check it and adapt. Record what you found in PROGRESS.md.
- **Review every two tasks:** after every two completed tasks (phase 1 and phase 2), stop and review before continuing:
  1. **Regression:** run the full test suite and confirm earlier modules still work: no changed public signatures, no broken callers, no deleted behaviour.
  2. **Modularity and reuse:** look for duplicated code across files, logic that should call an existing helper instead of re-implementing it, and files or functions that are getting long. Fix by reusing or extracting, not copying.
  `scripts/review.py` automates the checks (public API signatures, long files and functions, duplicate blocks). Run `python -m pytest` then `python scripts/review.py`, and add each new module's public names to its `API` table.
  3. Record the result in the PROGRESS.md session log (even "nothing to fix"), and commit any fixes separately from feature work.
- **Errors:** if you change how any failure is handled, update `docs/ERRORS.md` Part 1 in the same commit. If you hit a non-obvious problem while building (install trouble, API mismatch, platform quirk), add an entry to the `docs/ERRORS.md` Part 2 log: problem, cause, fix.

## Environment setup (new machine or fresh clone)

```powershell
git clone https://github.com/AditeyaAItronics/AI-prompt-injection.git
cd AI-prompt-injection
git config core.longpaths true          # Windows: avoids "Filename too long"
python -m venv .venv
.venv\Scripts\activate                  # Linux/macOS: source .venv/bin/activate
pip install -e ".[dev]"                 # add ,ml and ,bench extras as the plan requires
```

- GPU work needs the CUDA build of torch (see Task 7, Step 1).
- The judge needs **Ollama** running, with `ollama pull qwen2.5:7b` done (Task 11).
- Things that are **not in git** and must be recreated or copied on a new machine:
  - `models/firewall-deberta/` (the fine-tuned classifier, from Task 15). Re-download it from Kaggle output or the Hugging Face Hub, or retrain it.
  - `data/` (regenerate with the Task 13–14 commands)
  - `third_party/InjecAgent` (re-clone at the commit recorded in PROGRESS.md)

Commands:
- Run the tests: `python -m pytest -v`
- Start the service: `uvicorn service.app:create_app --factory --port 8000`

## Hardware

- **Local NVIDIA GPU:** runs the agent, the judge (Ollama) and the long resumable benchmark runs.
- **Kaggle GPU:** runs the classifier fine-tune (Task 15).
