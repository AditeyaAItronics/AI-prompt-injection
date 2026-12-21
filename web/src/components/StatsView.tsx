import { useState } from "react";
import { VERDICTS, type Stats, type Verdict } from "../api";

// Status colors (good / warning / critical). Each always appears with its label, never as color alone.
const COLOR: Record<Verdict, string> = { PASS: "#0aac23", FLAG: "#fbb315", BLOCK: "#dc3c3d" };
const pct = (n: number, total: number) => (total ? `${Math.round((n / total) * 100)}%` : "-");

function Tile({ label, value, note }: { label: string; value: string; note?: string }) {
  return (
    <div className="tile">
      <div className="tile-label">{label}</div>
      <div className="tile-value">{value}</div>
      {note && <div className="tile-note">{note}</div>}
    </div>
  );
}

type Day = Stats["per_day"][number];

// The last `days` UTC days ending today, with zeros for days that had no checks.
function fillDays(perDay: Day[], days: number, today: Date): Day[] {
  const byDay = new Map(perDay.map((d) => [d.day, d]));
  return Array.from({ length: days }, (_, i) => {
    const key = new Date(today.getTime() - (days - 1 - i) * 86400000).toISOString().slice(0, 10);
    return byDay.get(key) ?? { day: key };
  });
}

const W = 640, H = 220, PAD_L = 36, PAD_B = 28, PAD_T = 12, GAP = 2;

function DayChart({ days }: { days: Day[] }) {
  const [hover, setHover] = useState<number | null>(null);
  const totals = days.map((d) => VERDICTS.reduce((n, v) => n + (d[v] ?? 0), 0));
  const max = Math.max(1, ...totals);
  const plotW = W - PAD_L - 8, plotH = H - PAD_B - PAD_T;
  const slot = plotW / Math.max(1, days.length);
  const barW = Math.min(48, slot * 0.6);
  const y = (n: number) => (n / max) * plotH;
  const ticks = [0, Math.ceil(max / 2), max].filter((t, i, a) => a.indexOf(t) === i);
  return (
    <div className="chart-wrap">
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Checks per day, stacked by verdict" className="day-chart">
        {ticks.map((t) => (
          <g key={t}>
            <line x1={PAD_L} x2={W - 8} y1={PAD_T + plotH - y(t)} y2={PAD_T + plotH - y(t)} className="grid" />
            <text x={PAD_L - 6} y={PAD_T + plotH - y(t) + 4} textAnchor="end" className="axis">{t}</text>
          </g>
        ))}
        {days.map((d, i) => {
          const x = PAD_L + slot * i + (slot - barW) / 2;
          let base = PAD_T + plotH;
          const label = `${d.day}: ${VERDICTS.map((v) => `${d[v] ?? 0} ${v}`).join(", ")}`;
          const segs = VERDICTS.filter((v) => (d[v] ?? 0) > 0);
          return (
            <g key={d.day} aria-label={label} onMouseEnter={() => setHover(i)} onMouseLeave={() => setHover(null)}>
              <rect x={PAD_L + slot * i} y={PAD_T} width={slot} height={plotH} fill="transparent" />
              {segs.map((v, j) => {
                const h = Math.max(1, y(d[v] ?? 0) - (j < segs.length - 1 ? GAP : 0));
                base -= y(d[v] ?? 0);
                const top = j === segs.length - 1;
                return <rect key={v} x={x} y={base + (top ? 0 : GAP)} width={barW} height={h} rx={top ? 4 : 0} fill={COLOR[v]}
                  className={hover === i ? "seg hot" : "seg"} />;
              })}
              <text x={x + barW / 2} y={H - 8} textAnchor="middle" className="axis">{d.day.slice(5)}</text>
            </g>
          );
        })}
      </svg>
      {hover !== null && (
        <div className="chart-tip" style={{ left: `${((PAD_L + slot * hover + slot / 2) / W) * 100}%` }}>
          <b>{days[hover].day}</b>
          {VERDICTS.map((v) => <div key={v}><span className="swatch" style={{ background: COLOR[v] }} />{v} {days[hover][v] ?? 0}</div>)}
        </div>
      )}
    </div>
  );
}

export default function StatsView({ stats, today }: { stats: Stats; today?: Date }) {
  const [asTable, setAsTable] = useState(false);
  const [now] = useState(() => today ?? new Date());
  const n = (v: Verdict) => stats.by_verdict[v] ?? 0;
  return (
    <>
      <div className="tiles">
        <Tile label="Checks" value={String(stats.total)} note={`last ${stats.days} days`} />
        <Tile label="Blocked" value={pct(n("BLOCK"), stats.total)} note={`${n("BLOCK")} checks`} />
        <Tile label="Flagged" value={pct(n("FLAG"), stats.total)} note={`${n("FLAG")} checks`} />
        <Tile label="Median latency" value={stats.latency_p50_ms === null ? "-" : `${stats.latency_p50_ms.toFixed(0)} ms`}
          note={stats.latency_p95_ms === null ? undefined : `p95 ${stats.latency_p95_ms.toFixed(0)} ms`} />
        <Tile label="Judge used" value={String(stats.judge_used)} note={`unavailable ${stats.judge_unavailable}×`} />
      </div>
      <div className="card">
        <div className="card-head">
          <h3>Checks per day</h3>
          <div className="legend">
            {VERDICTS.map((v) => <span key={v} data-testid={`legend-${v}`}><span className="swatch" style={{ background: COLOR[v] }} />{v}</span>)}
          </div>
          <button type="button" className="button secondary" onClick={() => setAsTable((t) => !t)}>{asTable ? "Show as chart" : "Show as table"}</button>
        </div>
        {stats.per_day.length === 0 && <p className="muted">No checks in this period yet.</p>}
        {stats.per_day.length > 0 && !asTable && <DayChart days={fillDays(stats.per_day, stats.days, now)} />}
        {stats.per_day.length > 0 && asTable && (
          <table>
            <thead><tr><th>Day</th>{VERDICTS.map((v) => <th key={v}>{v}</th>)}</tr></thead>
            <tbody>{stats.per_day.map((d) => <tr key={d.day}><td>{d.day}</td>{VERDICTS.map((v) => <td key={v}>{d[v] ?? 0}</td>)}</tr>)}</tbody>
          </table>
        )}
      </div>
    </>
  );
}
