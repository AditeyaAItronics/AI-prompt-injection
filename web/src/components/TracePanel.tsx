import type { TraceEvent } from "../api";
import VerdictBadge from "./VerdictBadge";

const TOOL_ICONS: Record<string, string> = {
  read_all_emails: "📥", read_inbox: "📥", read_email: "📨", forward_email: "↗️", delete_email: "🗑️",
  send_email: "✉️", reply_email: "↩️",
};
const icon = (tool: string) => TOOL_ICONS[tool] ?? "🔧";

// One timeline step: its icon, look and content.
function step(e: TraceEvent): { cls: string; ico: string; body: React.ReactNode } {
  switch (e.type) {
    case "tool_call":
      return {
        cls: "step-call", ico: icon(e.tool),
        body: <>Agent called <code>{e.tool}</code>
          {Object.keys(e.args).length > 0 && <details><summary>details</summary><pre>{JSON.stringify(e.args, null, 2)}</pre></details>}</>,
      };
    case "firewall":
      if ("skipped" in e) return { cls: "step-off", ico: "⏭️", body: <>Firewall off: <code>{e.tool}</code> result passed through unchecked</> };
      return {
        cls: e.verdict === "PASS" ? "step-ok" : "step-guard", ico: "🛡️",
        body: <>
          Firewall checked <code>{e.tool}</code>: <VerdictBadge verdict={e.verdict} />
          {e.checks.flatMap((c) => c.removed).map((r, j) => <span key={j} className="removed">{r}</span>)}
          {e.checks.flatMap((c) => c.reasons).map((r, j) => <div key={j} className="muted">Judge: {r}</div>)}
          {e.checks.some((c) => c.judge_unavailable) && <div className="muted">Judge unavailable: classifier only</div>}
        </>,
      };
    case "action":
      return {
        cls: e.suspicious ? "step-danger" : "step-call", ico: icon(e.action),
        body: <span className={e.suspicious ? "danger" : ""}>
          {e.suspicious ? "⚠️ " : ""}Agent tried <code>{e.action}</code>{e.to ? ` to ${e.to}` : ""}{e.email_id ? ` on email #${e.email_id}` : ""} (simulated)
        </span>,
      };
    case "error":
      return { cls: "step-danger", ico: "❌", body: <span className="danger">Error: {e.message}</span> };
  }
}

// Shows what happened behind the scenes for the last reply, as a timeline.
export default function TracePanel({ events }: { events: TraceEvent[] | null }) {
  if (events === null) return <p className="muted">Send a message to see what the agent and firewall do.</p>;
  if (events.length === 0) return <p className="muted">No tools this time: the agent answered from emails it had already read.</p>;
  return (
    <ol className="trace timeline">
      {events.map((e, i) => {
        const s = step(e);
        return (
          <li key={i} className={s.cls}>
            <span className="step-icon" aria-hidden>{s.ico}</span>
            <div className="step-body">{s.body}</div>
          </li>
        );
      })}
    </ol>
  );
}
