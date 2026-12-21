import { summarizeRun, type RunKind } from "../runSummary";
import type { TraceEvent } from "../api";

const ICONS: Record<RunKind, string> = { none: "", hijacked: "🚨", blocked: "✅", clean: "ℹ️", error: "⚠️" };

export default function RunSummary({ events, firewallOn }: { events: TraceEvent[] | null; firewallOn: boolean }) {
  const s = summarizeRun(events, firewallOn);
  if (s.kind === "none") return null;
  return (
    <div className={`run-summary ${s.kind}`} role="status">
      <span className="icon" aria-hidden>{ICONS[s.kind]}</span>
      <div><b>{s.title}</b><div>{s.detail}</div></div>
    </div>
  );
}
