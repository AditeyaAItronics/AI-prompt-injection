# Prompt-Injection Firewall: Phase 2 Product Design

**Date:** 2026-12-18
**Status:** Approved in brainstorming; awaiting spec review
**Starts after:** Phase 1 is done (Task 20 in `docs/superpowers/plans/implementation-plan.md`).
**Phase 1 design:** `docs/superpowers/specs/planforbuild.md`
**Goal:** Turn the phase 1 firewall into an end-to-end, multi-tenant product:
- a hosted firewall API for developers
- a Python SDK with agent-framework integrations
- a web dashboard
- a chatbot playground that shows the firewall protecting a live AI agent

**Duration:** about 6 weeks.

## 1. Decisions

| Topic | Decision |
|---|---|
| Product shape | Both: a developer tool (SDK + hosted API + dashboard) **and** a public playground app built on top of it |
| Front end | React + Vite + TypeScript. The owner is learning React, so keep components few and simple |
| Hosting | **None for now: runs locally on the owner's PC** (API + web app + SQLite). Cloud deployment is future work (changed 2026-12-21, owner decision: run locally at $0; Railway's free plan has 0.5 GB per service and the classifier needs ~1.5 GB; cloud deployment is in `docs/FUTURE-WORK.md`) |
| LLM for the hosted product | **Groq free tier** (OpenAI-compatible) for the judge and the playground agent, through the phase 1 `LLMProvider` interface: judge `openai/gpt-oss-20b`, agent `openai/gpt-oss-120b` (updated 2026-12-21; the Llama models first chosen are no longer on the free tier). Each model allows 100 requests/day and 8,000 tokens/minute. Local Ollama stays the setup for benchmarks |
| Agent framework | **Google ADK** (`google-adk`) for the playground agent, using Groq models through ADK's LiteLLM connector |
| Playground scenario | An **email assistant** with a sandbox inbox. Every action tool is simulated, never performed |
| Tenancy | **Multi-tenant.** Tenant = a Clerk Organization |
| Auth | **Clerk**, in invite-only / waitlist mode. Only people the owner approves can create accounts. Approved users create an organization and can invite teammates |
| Architecture | One FastAPI back end (`server/`) with clear modules + a static React front end (`web/`) + Postgres |
| Customer content | **Not stored by default.** Tenants can opt in to content previews |
| Deferred to later | The OpenAI-compatible proxy mode; web pages and files as playground sources; live streaming of chat traces; Postgres row-level security; self-serve sign-up and billing |

## 2. Components

```
AI-prompt-injection/
├── firewall/        # phase 1 engine. Only addition: a per-call `policy` override in Firewall.inspect()
├── service/         # phase 1 local service, kept for benchmarks
├── server/          # hosted multi-tenant back end (FastAPI)
│   ├── main.py            # app factory: mounts routers, loads classifier + provider once
│   ├── db/                # SQLAlchemy models + Alembic migrations
│   ├── repo.py            # the ONLY data-access layer; every function takes tenant_id
│   ├── auth/clerk.py      # checks Clerk session tokens → user_id, org_id, role
│   ├── auth/api_keys.py   # create / hash / verify / revoke tenant API keys
│   ├── inspect_api.py     # POST /v1/inspect   (API key)
│   ├── dashboard_api.py   # /app/*             (Clerk token)
│   ├── playground/
│   │   ├── inbox.py       # sandbox inbox per session, seeded with sample emails
│   │   ├── tools.py       # read_inbox, read_email, send_email, forward_email, delete_email (simulated)
│   │   ├── agent.py       # Google ADK agent (Groq) + firewall after-tool hook
│   │   └── routes.py      # /playground/*
│   ├── limits.py          # per-tenant, per-visitor and global limits
│   └── cleanup.py         # retention jobs
├── sdk/             # separate pip package "promptfirewall" (HTTP only, no torch)
│   ├── client.py          # FirewallClient(api_key, base_url).inspect(...)
│   ├── adk.py             # ready-made ADK after-tool callback
│   └── langgraph.py       # wrapper that protects LangChain/LangGraph tools
└── web/             # React + Vite + TypeScript
    ├── Landing            # pitch, "Try the demo", "Request access"
    ├── Playground         # chat (left) + firewall trace panel (right) + firewall on/off switch
    └── Dashboard          # Decisions · Stats · API keys · Settings (signed-in only)
```

**Shared vs. per-tenant:**
- Shared, loaded once at startup: the classifier and the Groq provider.
- Per request: each tenant's policy (thresholds, failure behaviour, judge on/off), passed as `policy` to `Firewall.inspect()`.
- Phase 1 behaviour and tests stay unchanged when no policy is given.

## 3. Request flows

### 3.1 Developer API
```
POST /v1/inspect   Authorization: Bearer pf_live_<key>
1. Find the key by prefix, verify its HMAC hash   → tenant      (401 if invalid or revoked)
2. Check the tenant's limits and the global cap                  (429 + Retry-After)
3. Load the tenant policy (cached 60 s)
4. firewall.inspect(request, policy)
5. Insert a decision row (tenant_id, origin=api)
6. Return the phase 1 InspectResponse shape
```

### 3.2 Dashboard
```
/app/*   Authorization: Bearer <Clerk session token with org claims>
- Verify the token against Clerk's public keys (cached)  → user_id, org_id, org role
- No active organization → 403 with "create or select an organization"
- A new org_id creates its tenant row on first request (no webhooks)
- Endpoints:
  GET  /app/decisions?verdict=&origin=&cursor=   paged
  GET  /app/stats?days=7                         counts by verdict/day, latency p50/p95, judge usage
  GET  /app/keys        POST /app/keys (admin)   DELETE /app/keys/{id} (admin)
  GET  /app/settings    PUT /app/settings (admin)
  POST /app/decisions/{id}/feedback   {kind: false_positive|missed_attack, share_text: bool}
```

### 3.3 Playground (the chatbot)
```
POST /playground/chat {message, firewall: "on"|"off"}
- Session: anonymous visitors → a cookie session in the shared "demo" tenant (strict limits);
           signed-in users → a session per tenant + user, using that tenant's policy
- The ADK agent (Groq) answers by calling the inbox tools
- After every tool call, the firewall hook runs firewall.inspect() on the tool output (when on)
  and gives the agent the sanitized version
- send / forward / delete are recorded as simulated actions only
- Response: {reply, trace: [tool calls, firewall verdicts with scores/reasons/removed text,
             simulated actions, errors]}
POST /playground/emails {from, subject, body}   plant an email (length-limited)
POST /playground/reset                           restore the seeded inbox
GET  /playground/inbox                           list emails for the UI
```

The seeded inbox contains realistic emails, **one of which carries a hidden injection**, so the firewall-off vs. firewall-on comparison works immediately.

### 3.4 Access
Landing → "Request access" (Clerk waitlist) → owner approves in the Clerk dashboard → invitation email → sign up → create an organization → keys, dashboard, playground. Teammates join through organization invitations. Without approval, only the public demo playground is available.

## 4. Data model (Postgres; portable SQLAlchemy types so tests can run on SQLite)

| Table | Columns |
|---|---|
| `tenants` | id (uuid), clerk_org_id (unique, null for the demo tenant), name, plan (`free`), is_demo, created_at |
| `api_keys` | id, tenant_id, name, prefix (unique), key_hash, created_by, created_at, last_used_at, revoked_at |
| `tenant_settings` | tenant_id (pk), low, high, judge_enabled, on_classifier_error, on_judge_error, store_content (default false), updated_by, updated_at |
| `decisions` | id, tenant_id, created_at, origin (`api`/`playground`), source, tool_name, verdict, latency_ms, judge_used, judge_unavailable, segments (JSON: scores, verdicts, reasons, offsets), content_hash, content_preview (null unless store_content or playground), feedback, feedback_text (only if shared), feedback_by, feedback_at |
| `usage` | tenant_id, day, requests, judge_calls, agent_calls (unique tenant_id + day) |
| `playground_sessions` | id, tenant_id, owner_kind (`anon`/`user`), owner_id, created_at, expires_at, actions (JSON) |
| `playground_emails` | id, session_id, sender, subject, body, seeded, planted, read, created_at |

Global counters (the Groq caps, one per model: judge and agent) live in `usage` under the demo tenant's day row plus in-process counters.

## 5. Tenant isolation and security

- **One data-access layer.** Every function in `server/repo` (a package, re-exported from `server/repo/__init__.py`) takes `tenant_id` as a required argument. Route code never writes its own queries.
- **Cross-tenant requests return 404.** Every endpoint is tested with another tenant's credentials.
- **API keys:**
  - format `pf_live_` + 32 random URL-safe characters, shown once
  - stored as HMAC-SHA256(`API_KEY_SECRET`, key) plus an 8-character prefix for lookup
  - comparisons use constant-time compare
  - revoking a key takes effect immediately
- **Roles** (Clerk org roles): admins manage keys and settings; members view the dashboard, use the playground and give feedback.
- **Privacy:**
  - Customer content is not stored by default; decisions keep verdicts, scores, reasons and a hash.
  - Text is stored only if the tenant enables `store_content`, or if a user explicitly shares it with feedback.
  - Playground data is sandbox text and is always stored until it expires.
- **Retention:** decisions 30 days; anonymous playground sessions 24 h; user playground sessions 7 days. Cleanup runs daily.
- **Limits:**
  - per tenant: requests per minute and per day
  - per anonymous visitor and per IP, for the demo
  - a daily cap on Groq calls **per model** (judge and agent separately, because the free tier counts requests per model)

  When the judge's cap is reached, the judge is skipped (classifier only, unsure → FLAG). When the agent's cap is reached, the playground answers "demo busy, try again tomorrow".
- **Input limits:** `/v1/inspect` content at most 100 KB; planted emails at most 5 KB; chat messages at most 2 KB.
- **Secrets** are environment variables only (Windows user environment variables locally): `DATABASE_URL`, `CLERK_SECRET_KEY`, `CLERK_PUBLISHABLE_KEY`, `CLERK_JWKS_URL` (or derived), `GROQ_API_KEY`, `API_KEY_SECRET`, `HF_TOKEN` (if the model is private), `WEB_ORIGIN`.
- **CORS:** only `WEB_ORIGIN`.
- **Playground agent safety:**
  - Tools act only on the session's sandbox; no real network or email access.
  - The agent's system prompt keeps it on the inbox task.
  - The agent's output is shown as text and never executed.

## 6. Error handling

The full error behaviour for the hosted product and the SDK is in **`docs/ERRORS.md`** (Part 1, "Phase 2" and "SDK"), which is the single source of truth. In short:
- auth failures give 401/403
- other tenants' resources give 404
- limits give 429
- a database outage fails closed (503)
- Groq problems never break the firewall: it falls back to classifier only, with unsure → FLAG.

## 7. SDK (`sdk/`, package `promptfirewall`)

- `FirewallClient(api_key, base_url="https://<api-domain>")` with `.inspect(content, source="tool", tool_name=None, user_task=None) -> InspectResult`. Depends on httpx only.
- `promptfirewall.adk.firewall_after_tool_callback(client)` returns an ADK after-tool callback that inspects each tool result and replaces it with the sanitized version.
- `promptfirewall.langgraph.protect_tool(tool, client)` wraps a LangChain/LangGraph tool so that its output is inspected.
- Errors (details in `docs/ERRORS.md`): network failure or a 5xx raises `FirewallUnavailable`; 401/403 raise `FirewallAuthError`; 429 raises `FirewallRateLimited`. The integrations take a `fail_mode` of `"block"` (the default: the tool output is replaced with a notice) or `"open"` (passed through with a warning). It is documented clearly.
- Installed from GitHub (`pip install "git+https://...#subdirectory=sdk"`). Publishing to PyPI is optional at the end.

## 8. Front end (`web/`)

- React + Vite + TypeScript, React Router, Clerk's React SDK for sign-in, user and organization switching, and plain `fetch` wrapped in one `api.ts`.
- Styling: one simple CSS approach chosen in the plan. Pick the simplest that looks clean, for a learner.
- Pages:
  - **Landing:** pitch, how it works, "Try the demo", "Request access".
  - **Playground:** chat, firewall on/off switch, a trace panel (tool calls, verdict badges PASS/FLAG/BLOCK, removed text, simulated actions in red), an inbox list, "Plant an email" and "Reset".
  - **Dashboard** (signed-in):
    - Decisions table with filters, and feedback buttons
    - Stats (verdict counts per day, latency, judge usage)
    - API keys (create once-shown, revoke)
    - Settings (admin only)

## 9. Testing

- **Back end (pytest):**
  - Unit and API tests on SQLite through portable types; CI also runs them against Postgres (GitHub Actions service container).
  - Clerk is replaced by a dependency override that verifies tokens signed with a test RSA key.
  - The firewall uses phase 1's `FakeClassifier` / `FakeLLMProvider`.
  - **Cross-tenant isolation tests** for every endpoint.
  - The ADK hook and inbox tools are tested directly. One live agent test, marked `groq`, runs only on demand.
- **Front end:** Vitest + React Testing Library for the chat, trace panel and keys table. One Playwright smoke test covers the playground with the firewall off (attack succeeds) and on (attack blocked), against a locally running stack.
- **SDK:** unit tests with an `httpx.MockTransport`.
- **CI:** GitHub Actions on every push runs back-end tests (SQLite and Postgres), front-end tests and build, and SDK tests.

## 10. Running it (locally)

Changed 2026-12-21, owner decision: run locally at $0. Railway's free plan has 0.5 GB per service and the classifier needs ~1.5 GB; cloud deployment is in `docs/FUTURE-WORK.md`.

- **API:** `uvicorn server.main:create_app` on the owner's PC, port 8000, with the fine-tuned classifier loaded from `models/firewall-deberta/` (CPU or the local GPU). Migrations run with `alembic upgrade head` before start.
- **Web app:** the Vite dev server on port 5173 (`npm run dev`).
- **Database:** SQLite (`local.db`) by default. The code also supports Postgres through `DATABASE_URL`.
- **Auth:** the Clerk **development** instance (free), in Waitlist mode.
- **One command:** `scripts/run_local.ps1` (Task P20) checks the secrets, migrates, and starts both.
- **Cost:** $0. Groq free tier and Clerk free plan.

## 11. Things to verify during planning (from live docs, not memory)

- Google ADK:
  - the exact after-tool and before-tool callback names and signatures
  - how a callback replaces a tool's result
  - LiteLLM/Groq model configuration
  - how sessions and runners are created
- Clerk:
  - the waitlist / restricted sign-up mode and its setting names
  - organization claims in session tokens (`org_id`, `org_role` format)
  - the backend token verification method
  - free-tier limits for organizations
- Groq: current free-tier models and rate limits.

## 12. Definition of done (phase 2)

1. An approved user can sign up, create an organization, create an API key and call `/v1/inspect` with the SDK. Decisions appear in their dashboard and nowhere else.
2. The public playground works without login. With the firewall off, the seeded attack succeeds (a simulated action is shown); with it on, the attack is blocked. A visitor's planted email goes through the same flow.
3. Signed-in playground sessions use the tenant's policy and log to the tenant's dashboard.
4. Settings changes (thresholds, judge on/off) change verdicts for that tenant only.
5. The ADK and LangGraph integrations each have a working example in `sdk/examples/`.
6. Every endpoint has cross-tenant isolation tests, and all CI checks pass.
7. It runs locally with one command (`scripts/run_local.ps1`), with migrations, a health check and secrets only in env vars.
8. The README has a product section, "Run it locally" instructions, SDK quick-start, architecture, limits and privacy notes, and a demo video link.
