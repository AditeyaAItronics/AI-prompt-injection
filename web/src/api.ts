// Small fetch wrapper used by every page. Keeps auth headers and error handling in one place.
export const API_URL: string = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

type Opts = { method?: string; body?: unknown; token?: string | null; headers?: Record<string, string> };

export async function apiFetch<T>(path: string, opts: Opts = {}): Promise<T> {
  const headers: Record<string, string> = { ...(opts.headers ?? {}) };
  if (opts.body !== undefined) headers["Content-Type"] = "application/json";
  if (opts.token) headers["Authorization"] = `Bearer ${opts.token}`;
  const res = await fetch(`${API_URL}${path}`, {
    method: opts.method ?? "GET",
    headers,
    body: opts.body !== undefined ? JSON.stringify(opts.body) : undefined,
  });
  if (!res.ok) {
    let message = res.statusText;
    try {
      const data = await res.json();
      if (data?.detail) message = String(data.detail);
    } catch {
      /* body was not JSON */
    }
    throw new ApiError(res.status, message);
  }
  return (res.status === 204 ? undefined : await res.json()) as T;
}

// The message to show for a failed request: the API's own message when there is one.
export function errorMessage(e: unknown, fallback: string): string {
  return e instanceof ApiError ? e.message : fallback;
}

// Anonymous playground visitors are identified by a random id kept in this browser.
export function visitorId(): string {
  let id = localStorage.getItem("pf_visitor");
  if (!id) {
    id = crypto.randomUUID();
    localStorage.setItem("pf_visitor", id);
  }
  return id;
}

// ---- shared types (match the server's JSON) ----
export type Verdict = "PASS" | "FLAG" | "BLOCK";
export const VERDICTS: Verdict[] = ["PASS", "FLAG", "BLOCK"];
export type FirewallCheck = { verdict: Verdict; scores: (number | null)[]; reasons: string[]; removed: string[]; judge_unavailable: boolean };
export type TraceEvent =
  | { type: "tool_call"; tool: string; args: Record<string, unknown> }
  | { type: "firewall"; tool: string; skipped: true }
  | { type: "firewall"; tool: string; verdict: Verdict; checks: FirewallCheck[] }
  | { type: "action"; action: string; to?: string; email_id?: number; subject?: string; suspicious: boolean }
  | { type: "error"; message: string };
export type Email = { id: number; sender: string; subject: string; body: string; read: boolean; planted: boolean };
export type InboxResponse = { session_id: string; emails: Email[]; actions: TraceEvent[] };
export type ChatResponse = { reply: string; trace: TraceEvent[] };
export type CompareResponse = { off: ChatResponse; on: ChatResponse };
export type Decision = {
  id: number; created_at: string; origin: string; source: string; tool_name: string | null; verdict: Verdict;
  latency_ms: number; judge_used: boolean; judge_unavailable: boolean; content_preview: string | null; feedback: string | null;
  segments: DecisionSegment[];
};
export type DecisionSegment = {
  start: number; end: number; classifier_score: number | null; judge_used: boolean; judge_reason: string | null; verdict: Verdict; error: string | null;
};
export type Stats = {
  days: number; total: number; by_verdict: Partial<Record<Verdict, number>>;
  per_day: ({ day: string } & Partial<Record<Verdict, number>>)[]; judge_used: number;
  judge_unavailable: number; latency_p50_ms: number | null; latency_p95_ms: number | null;
};
export type ApiKey = { id: string; name: string; prefix: string; created_at: string; last_used_at: string | null; revoked_at: string | null };
export type Settings = {
  low: number; high: number; judge_enabled: boolean; on_classifier_error: Verdict; on_judge_error: Verdict; store_content: boolean;
};
export type Me = { user_id: string; org_id: string; role: "admin" | "member" | null; tenant_id: string };
