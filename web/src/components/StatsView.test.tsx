import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { Stats } from "../api";
import StatsView from "./StatsView";

const stats: Stats = {
  days: 7, total: 10, by_verdict: { PASS: 6, FLAG: 1, BLOCK: 3 }, judge_used: 2, judge_unavailable: 0,
  latency_p50_ms: 212.4, latency_p95_ms: 900,
  per_day: [{ day: "2026-12-20", PASS: 4, BLOCK: 1 }, { day: "2026-12-21", PASS: 2, FLAG: 1, BLOCK: 2 }],
};

it("shows headline tiles", () => {
  render(<StatsView stats={stats} />);
  expect(screen.getByText("Checks").nextSibling).toHaveTextContent("10");
  expect(screen.getByText("Blocked").nextSibling).toHaveTextContent("30%");
  expect(screen.getByText("Median latency").nextSibling).toHaveTextContent("212 ms");
});

it("draws one labelled stacked bar per day with a legend", () => {
  render(<StatsView stats={stats} />);
  expect(screen.getByRole("img", { name: /checks per day/i })).toBeInTheDocument();
  expect(screen.getByLabelText("2026-12-21: 2 PASS, 1 FLAG, 2 BLOCK")).toBeInTheDocument();
  expect(screen.getByLabelText("2026-12-20: 4 PASS, 0 FLAG, 1 BLOCK")).toBeInTheDocument();
  for (const v of ["PASS", "FLAG", "BLOCK"]) expect(screen.getByTestId(`legend-${v}`)).toBeInTheDocument();
});

it("can show the same numbers as a table", async () => {
  render(<StatsView stats={stats} />);
  await userEvent.click(screen.getByRole("button", { name: /show as table/i }));
  const row = screen.getByRole("row", { name: /2026-12-21/ });
  expect(row).toHaveTextContent("2026-12-21212");
});

it("draws every day of the range, empty days included", () => {
  const { container } = render(<StatsView stats={stats} today={new Date("2026-12-21T10:00:00Z")} />);
  expect(container.querySelectorAll(".day-chart g[aria-label]")).toHaveLength(7);
  expect(screen.getByLabelText("2026-12-15: 0 PASS, 0 FLAG, 0 BLOCK")).toBeInTheDocument();
});
