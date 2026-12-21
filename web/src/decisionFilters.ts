export type Filters = { verdict: string; origin: string; tool: string; q: string; days: string };
export const EMPTY_FILTERS: Filters = { verdict: "", origin: "", tool: "", q: "", days: "" };

// "?verdict=BLOCK&q=..." for /app/decisions; empty filters are left out.
export function decisionsQuery(f: Filters): string {
  const p = new URLSearchParams();
  for (const [k, v] of Object.entries(f)) if (v.trim()) p.set(k, v.trim());
  const s = p.toString();
  return s ? `?${s}` : "";
}
