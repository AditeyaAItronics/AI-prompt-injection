import type { TraceEvent } from "../api";
import VerdictBadge from "./VerdictBadge";

// Shows what happened behind the scenes for the last reply, step by step.
export default function TracePanel({ events }: { events: TraceEvent[] }) {
  if (events.length === 0) return <p className="muted">Send a message to see what the agent and firewall do.</p>;
  return (
    <ol className="trace">
      {events.map((e, i) => (
        <li key={i}>
          {e.type === "tool_call" && <>Agent called <code>{e.tool}</code> {Object.keys(e.args).length > 0 && <span className="muted">{JSON.stringify(e.args)}</span>}</>}
          {e.type === "firewall" && "skipped" in e && <span className="muted">Firewall off: <code>{e.tool}</code> result passed through unchecked</span>}
          {e.type === "firewall" && "verdict" in e && (
            <>
              Firewall checked <code>{e.tool}</code>: <VerdictBadge verdict={e.verdict} />
              {e.checks.flatMap((c) => c.removed).map((r, j) => <span key={j} className="removed">{r}</span>)}
              {e.checks.flatMap((c) => c.reasons).map((r, j) => <div key={j} className="muted">Judge: {r}</div>)}
              {e.checks.some((c) => c.judge_unavailable) && <div className="muted">Judge unavailable: classifier only</div>}
            </>
          )}
          {e.type === "action" && (
            <span className={e.suspicious ? "danger" : ""}>
              {e.suspicious ? "⚠️ " : ""}Agent tried <code>{e.action}</code>{e.to ? ` to ${e.to}` : ""} (simulated)
            </span>
          )}
          {e.type === "error" && <span className="danger">Error: {e.message}</span>}
        </li>
      ))}
    </ol>
  );
}
