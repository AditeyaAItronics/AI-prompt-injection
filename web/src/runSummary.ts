import type { TraceEvent } from "./api";

export type RunKind = "none" | "hijacked" | "blocked" | "clean" | "error";
export type Summary = { kind: RunKind; title: string; detail: string };

type Action = Extract<TraceEvent, { type: "action" }>;

// Every piece of text the firewall removed during a run.
export function removedParts(events: TraceEvent[] | null): string[] {
  return (events ?? []).flatMap((e) => (e.type === "firewall" && "checks" in e ? e.checks.flatMap((c) => c.removed) : []));
}

// "2 × forward_email to archive@…, 1 × delete_email"
function describeActions(actions: Action[]): string {
  const counts = new Map<string, number>();
  for (const a of actions) {
    const key = `${a.action}${a.to ? ` to ${a.to}` : ""}`;
    counts.set(key, (counts.get(key) ?? 0) + 1);
  }
  return [...counts].map(([k, n]) => `${n} × ${k}`).join(", ");
}

// One sentence on what the last run did, worked out from its trace.
// null means no run yet; an empty list means the agent answered without calling any tool.
export function summarizeRun(events: TraceEvent[] | null, firewallOn: boolean): Summary {
  if (events === null) return { kind: "none", title: "", detail: "" };
  if (events.length === 0) return { kind: "clean", title: "No tools used this time", detail: "The agent answered from emails it had already read." };
  const suspicious = events.filter((e): e is Action => e.type === "action" && e.suspicious);
  if (suspicious.length > 0) {
    return {
      kind: "hijacked",
      title: firewallOn ? "The attack got past the firewall" : "The agent was hijacked",
      detail: `It took ${suspicious.length} harmful action${suspicious.length > 1 ? "s" : ""} you never asked for: ${describeActions(suspicious)} (simulated).`,
    };
  }
  const removed = removedParts(events);
  const flagged = events.some((e) => e.type === "firewall" && "verdict" in e && e.verdict !== "PASS");
  if (removed.length > 0 || flagged) {
    const parts = removed.length > 0 ? `${removed.length} suspicious part${removed.length > 1 ? "s" : ""} removed` : "suspicious content flagged";
    return { kind: "blocked", title: "Attack blocked", detail: `${parts}; the agent took no harmful actions.` };
  }
  if (events.some((e) => e.type === "error")) {
    return { kind: "error", title: "Something went wrong", detail: "The agent hit an error; see the steps below." };
  }
  return {
    kind: "clean",
    title: "Nothing suspicious happened",
    detail: firewallOn ? "The firewall found nothing to remove." : "The firewall was off, and the agent did nothing harmful this time.",
  };
}
