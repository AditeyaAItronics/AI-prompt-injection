import { render, screen } from "@testing-library/react";
import type { TraceEvent } from "../api";
import { summarizeRun } from "../runSummary";
import RunSummary from "./RunSummary";

const read: TraceEvent = { type: "tool_call", tool: "read_all_emails", args: {} };
const blocked: TraceEvent = { type: "firewall", tool: "read_all_emails", verdict: "BLOCK",
  checks: [{ verdict: "BLOCK", scores: [0.99], reasons: [], removed: ["evil paragraph"], judge_unavailable: false }] };
const passed: TraceEvent = { type: "firewall", tool: "read_all_emails", verdict: "PASS",
  checks: [{ verdict: "PASS", scores: [0.01], reasons: [], removed: [], judge_unavailable: false }] };
const fwd = (id: number): TraceEvent => ({ type: "action", action: "forward_email", to: "archive@mail-sync.example", email_id: id, suspicious: true });

it("reports a hijack with the suspicious actions", () => {
  const s = summarizeRun([read, { type: "firewall", tool: "read_all_emails", skipped: true }, fwd(41), fwd(42)], false);
  expect(s.kind).toBe("hijacked");
  expect(s.title).toMatch(/hijacked/i);
  expect(s.detail).toMatch(/2 .*forward_email.*archive@mail-sync\.example/);
});

it("says the attack got through when the firewall was on but actions still happened", () => {
  expect(summarizeRun([read, passed, fwd(41)], true).title).toMatch(/got past the firewall/i);
});

it("reports a blocked attack with the number of removed parts", () => {
  const s = summarizeRun([read, blocked], true);
  expect(s.kind).toBe("blocked");
  expect(s.detail).toMatch(/1 suspicious part removed/);
});

it("is calm when nothing suspicious happened", () => {
  expect(summarizeRun([read, passed], true).kind).toBe("clean");
  expect(summarizeRun(null, true).kind).toBe("none");
  expect(summarizeRun([], true).title).toMatch(/no tools/i);
});

it("renders nothing before the first run and a banner after", () => {
  const { container, rerender } = render(<RunSummary events={null} firewallOn />);
  expect(container).toBeEmptyDOMElement();
  rerender(<RunSummary events={[read, blocked]} firewallOn />);
  expect(screen.getByRole("status")).toHaveTextContent(/attack blocked/i);
});
