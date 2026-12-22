import { summarizeRun, type RunKind } from "../runSummary";
import type { TraceEvent } from "../api";

const STAMPS: Record<RunKind, string> = { none: "", hijacked: "HIJACKED", blocked: "HELD", clean: "CLEAN", error: "ERROR" };

export default function RunSummary({ events, firewallOn }: { events: TraceEvent[] | null; firewallOn: boolean }) {
  const s = summarizeRun(events, firewallOn);
  if (s.kind === "none") return null;
  return (
    <div className={`run-summary ${s.kind}`} role="status">
      <span className="stamp" aria-hidden>{STAMPS[s.kind]}</span>
      <div><b>{s.title}</b><div>{s.detail}</div></div>
    </div>
  );
}
