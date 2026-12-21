import type { Stats, Verdict } from "../api";

const VERDICTS: Verdict[] = ["PASS", "FLAG", "BLOCK"];

export default function StatsView({ stats }: { stats: Stats }) {
  const max = Math.max(1, ...stats.per_day.map((d) => VERDICTS.reduce((n, v) => n + (d[v] ?? 0), 0)));
  return (
    <div className="grid-2">
      <div className="card">
        <h3>Last {stats.days} days</h3>
        <p><b>{stats.total}</b> inspections · {VERDICTS.map((v) => `${v} ${stats.by_verdict[v] ?? 0}`).join(" · ")}</p>
        <p className="muted">Judge used {stats.judge_used} times · unavailable {stats.judge_unavailable} times</p>
        <p className="muted">Latency p50 {stats.latency_p50_ms?.toFixed(0) ?? "-"} ms · p95 {stats.latency_p95_ms?.toFixed(0) ?? "-"} ms</p>
      </div>
      <div className="card">
        <h3>Per day</h3>
        {stats.per_day.map((d) => (
          <div key={d.day} style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <span className="muted" style={{ width: 90 }}>{d.day}</span>
            {VERDICTS.map((v) => (
              <span key={v} className={`badge ${v}`} title={`${v}: ${d[v] ?? 0}`}
                style={{ width: `${((d[v] ?? 0) / max) * 100}%`, minWidth: d[v] ? 24 : 0 }}>{d[v] || ""}</span>
            ))}
          </div>
        ))}
      </div>
    </div>
  );
}
