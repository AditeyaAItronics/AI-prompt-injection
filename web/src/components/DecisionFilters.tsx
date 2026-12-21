import { VERDICTS } from "../api";
import { decisionsQuery, EMPTY_FILTERS, type Filters } from "../decisionFilters";

export default function DecisionFilters({ filters, onChange }: { filters: Filters; onChange: (f: Filters) => void }) {
  const set = (k: keyof Filters) => (e: { target: { value: string } }) => onChange({ ...filters, [k]: e.target.value });
  return (
    <div className="filters" role="search">
      <select aria-label="Verdict" value={filters.verdict} onChange={set("verdict")}>
        <option value="">All verdicts</option>
        {VERDICTS.map((v) => <option key={v} value={v}>{v}</option>)}
      </select>
      <select aria-label="Source" value={filters.origin} onChange={set("origin")}>
        <option value="">All sources</option>
        <option value="api">API</option>
        <option value="playground">Playground</option>
      </select>
      <select aria-label="Time range" value={filters.days} onChange={set("days")}>
        <option value="">Any time</option>
        <option value="1">Last 24 hours</option>
        <option value="7">Last 7 days</option>
        <option value="30">Last 30 days</option>
      </select>
      <input aria-label="Tool" placeholder="Tool name" value={filters.tool} onChange={set("tool")} />
      <input aria-label="Search text" type="search" placeholder="Search stored text" value={filters.q} onChange={set("q")} />
      {decisionsQuery(filters) && <button type="button" className="button secondary" onClick={() => onChange(EMPTY_FILTERS)}>Clear</button>}
    </div>
  );
}
