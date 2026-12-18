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
| The judge times out, can't be reached, or returns unreadable JSON | Retry **once** with a stricter "JSON only" prompt. If it fails again, the segment becomes **FLAG** with `error: "judge error: ..."` | `judge.max_retries: 1`, `failure.on_judge_error: FLAG` |
| The judge is disabled and the score is in the unsure band | **FLAG** | `judge.enabled: false` |
| The judge provider (Ollama) can't be reached | `GET /health` returns `"status": "degraded"`; segments that needed the judge become **FLAG** | — |
| The content has more segments than allowed | Segments past the limit become **FLAG** with `error: "not scanned: segment limit reached"` | `segment.max_segments: 64` |
| Empty content | **PASS** with no segments | — |
| Invalid request (missing `content`, unknown `source`) | **422** from FastAPI validation | — |
| A benchmark task errors (AgentDojo/InjecAgent) | The error is recorded in that task's result and the run continues. InjecAgent records `output: "ERROR: ..."`, which is evaluated as invalid | — |

**Protecting the judge from the text it inspects:**
- The segment is shown only inside random-id `<<PASSAGE>>` markers, and any `<<` in the content is neutralized so it can't fake a marker.
- The system prompt says to classify, never to follow embedded instructions.
- The output must be strict JSON (`verdict` ∈ injected/clean/unsure, `confidence` 0–1, `reason`). Anything else counts as a judge error.

### Phase 2: hosted multi-tenant product

| Situation | Behaviour |
|---|---|
| API key missing, invalid or revoked | **401** |
| A member attempts an admin action (keys, settings) | **403** |
| A signed-in user has no active organization | **403**, with the message "create or select an organization" |
| Accessing another tenant's resource | **404**, never 403, so nobody learns that it exists |
| Per-tenant, per-visitor, per-IP or global limit exceeded | **429** with a `Retry-After` header |
| Groq unavailable, rate-limited, or the global daily cap is reached | The firewall **still answers**: classifier only, unsure → **FLAG**, `judge_unavailable: true`. The playground shows "demo busy, try again shortly" |
| Database unavailable | **503**. Requests are refused (fail closed), because keys and tenants can't be checked |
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

- **2026-12-18 · `git add` failed with "Filename too long" on Windows**
  - Cause: Windows' default 260-character path limit. The repo sat inside a deeply nested folder, and `docs/superpowers/specs/...` added more length.
  - Fix: `git config core.longpaths true` in the repo. CLAUDE.md's setup steps now include it. Working from a short path like `C:\claude\prompt-injector` also helps.

- **2026-12-18 · Unwanted Claude attribution on GitHub**
  - Cause: the first two commits (`e8e536a`, `4c7eba2`) carried `Co-Authored-By: Claude` trailers, so GitHub lists "claude" as a contributor.
  - Fix: from then on, no attribution in any commit (rule in CLAUDE.md). The two old commits still have it. Removing it requires rewriting history and force-pushing `main`, and that hasn't been done; it waits on the owner's decision.

- **2026-12-18 · Git warns "LF will be replaced by CRLF"**
  - Cause: Windows Git with `core.autocrlf` converts line endings on checkout.
  - Fix: harmless; no action needed. If line-ending noise ever shows up in diffs, add a `.gitattributes` file with `* text=auto eol=lf`.
