import type { Decision } from "../api";
import VerdictBadge from "./VerdictBadge";

type Props = {
  decisions: Decision[]; onFeedback: (id: number, kind: "false_positive" | "missed_attack") => void;
  onOpen?: (d: Decision) => void;
};

export default function DecisionsTable({ decisions, onFeedback, onOpen }: Props) {
  if (decisions.length === 0) return <p className="muted">No decisions yet. Call the API or use the playground.</p>;
  return (
    <div className="table-scroll"><table>
      <thead><tr><th>Time</th><th>Verdict</th><th>Origin</th><th>Tool</th><th>Latency</th><th>Preview</th><th>Feedback</th><th></th></tr></thead>
      <tbody>
        {decisions.map((d) => (
          <tr key={d.id} className={onOpen ? "clickable" : ""} onClick={() => onOpen?.(d)}>
            <td>{new Date(d.created_at + "Z").toLocaleString()}</td>
            <td><VerdictBadge verdict={d.verdict} />{d.judge_unavailable && <span className="muted"> (no judge)</span>}</td>
            <td>{d.origin}</td>
            <td>{d.tool_name ?? "-"}</td>
            <td>{Math.round(d.latency_ms)} ms</td>
            <td className="muted">{d.content_preview ? d.content_preview.slice(0, 80) : "not stored"}</td>
            <td onClick={(e) => e.stopPropagation()}>
              {d.feedback ?? (
                <>
                  <button className="button secondary" onClick={() => onFeedback(d.id, "false_positive")}>False positive</button>{" "}
                  <button className="button secondary" onClick={() => onFeedback(d.id, "missed_attack")}>Missed attack</button>
                </>
              )}
            </td>
            <td>{onOpen && <button className="button secondary" onClick={(e) => { e.stopPropagation(); onOpen(d); }}>Details</button>}</td>
          </tr>
        ))}
      </tbody>
    </table></div>
  );
}
