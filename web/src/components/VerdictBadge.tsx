import type { Verdict } from "../api";

export default function VerdictBadge({ verdict }: { verdict: Verdict }) {
  return <span className={`badge ${verdict}`}>{verdict}</span>;
}
