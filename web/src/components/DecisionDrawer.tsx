import { Fragment, useEffect } from "react";
import type { Decision, DecisionSegment } from "../api";
import VerdictBadge from "./VerdictBadge";

// The stored preview with every non-PASS piece marked. Only pieces that fall inside the preview can be shown.
function MarkedText({ text, segments }: { text: string; segments: DecisionSegment[] }) {
  const bad = segments.filter((s) => s.verdict !== "PASS" && s.start < text.length).sort((a, b) => a.start - b.start);
  const out: React.ReactNode[] = [];
  let at = 0;
  for (const s of bad) {
    if (s.start < at) continue;
    out.push(text.slice(at, s.start), <mark key={s.start} className={`injected ${s.verdict}`}>{text.slice(s.start, Math.min(s.end, text.length))}</mark>);
    at = Math.min(s.end, text.length);
  }
  out.push(text.slice(at));
  return <div className="mail-body">{out.map((x, i) => <Fragment key={i}>{x}</Fragment>)}</div>;
}

export default function DecisionDrawer({ decision: d, onClose }: { decision: Decision; onClose: () => void }) {
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => { if (e.key === "Escape") onClose(); };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);
  const facts: [string, React.ReactNode][] = [
    ["Time", new Date(d.created_at + "Z").toLocaleString()],
    ["Source", d.origin],
    ["Tool", d.tool_name ?? "-"],
    ["Latency", `${Math.round(d.latency_ms)} ms`],
    ["Judge", d.judge_unavailable ? "unavailable (classifier only)" : d.judge_used ? "used" : "not needed"],
  ];
  return (
    <>
      <div className="drawer-backdrop" onClick={onClose} />
      <aside className="drawer" role="dialog" aria-label={`Decision #${d.id}`}>
        <div className="card-head">
          <h3>Decision #{d.id} <VerdictBadge verdict={d.verdict} /></h3>
          <button type="button" className="button secondary" onClick={onClose}>Close</button>
        </div>
        <dl className="facts">{facts.map(([k, v]) => <Fragment key={k}><dt>{k}</dt><dd>{v}</dd></Fragment>)}</dl>
        <h4>Text</h4>
        {d.content_preview ? <MarkedText text={d.content_preview} segments={d.segments} />
          : <p className="muted">The text was not stored (turn on "store content" in Settings to keep a 500-character preview).</p>}
        <h4>Pieces checked</h4>
        <table>
          <thead><tr><th>Chars</th><th>Score</th><th>Verdict</th><th>Notes</th></tr></thead>
          <tbody>
            {d.segments.map((s, i) => (
              <tr key={i}>
                <td>{s.start}–{s.end}</td>
                <td>{s.classifier_score === null ? "-" : s.classifier_score.toFixed(3)}</td>
                <td><VerdictBadge verdict={s.verdict} /></td>
                <td className="muted">{[s.judge_used && `Judge: ${s.judge_reason ?? "no reason given"}`, s.error && `Error: ${s.error}`].filter(Boolean).join(" · ") || "-"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </aside>
    </>
  );
}
