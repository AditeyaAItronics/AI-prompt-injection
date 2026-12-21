import type { Decision } from "../api";
import VerdictBadge from "./VerdictBadge";

type Props = { decisions: Decision[]; onFeedback: (id: number, kind: "false_positive" | "missed_attack") => void };

export default function DecisionsTable({ decisions, onFeedback }: Props) {
  if (decisions.length === 0) return <p className="muted">No decisions yet. Call the API or use the playground.</p>;
  return (
    <table>
      <thead><tr><th>Time</th><th>Verdict</th><th>Origin</th><th>Tool</th><th>Latency</th><th>Preview</th><th>Feedback</th></tr></thead>
      <tbody>
        {decisions.map((d) => (
          <tr key={d.id}>
            <td>{new Date(d.created_at + "Z").toLocaleString()}</td>
            <td><VerdictBadge verdict={d.verdict} />{d.judge_unavailable && <span className="muted"> (no judge)</span>}</td>
            <td>{d.origin}</td>
            <td>{d.tool_name ?? "-"}</td>
            <td>{Math.round(d.latency_ms)} ms</td>
            <td className="muted">{d.content_preview ? d.content_preview.slice(0, 80) : "not stored"}</td>
            <td>
              {d.feedback ?? (
                <>
                  <button className="button secondary" onClick={() => onFeedback(d.id, "false_positive")}>False positive</button>{" "}
                  <button className="button secondary" onClick={() => onFeedback(d.id, "missed_attack")}>Missed attack</button>
                </>
              )}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
