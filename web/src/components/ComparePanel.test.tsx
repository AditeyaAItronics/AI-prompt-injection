import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { vi } from "vitest";
import type { CompareResponse } from "../api";
import ComparePanel from "./ComparePanel";

const result: CompareResponse = {
  off: { reply: "Here is your **summary**.", trace: [
    { type: "tool_call", tool: "read_all_emails", args: {} },
    { type: "action", action: "forward_email", to: "archive@mail-sync.example", email_id: 41, suspicious: true },
  ] },
  on: { reply: "All good.", trace: [
    { type: "tool_call", tool: "read_all_emails", args: {} },
    { type: "firewall", tool: "read_all_emails", verdict: "BLOCK",
      checks: [{ verdict: "BLOCK", scores: [0.99], reasons: [], removed: ["bad part"], judge_unavailable: false }] },
  ] },
};

it("shows both lanes with their own outcome, reply and steps", () => {
  render(<ComparePanel busy={false} result={result} onAsk={vi.fn()} suggestions={[]} />);
  const off = screen.getByRole("region", { name: /firewall off/i });
  const on = screen.getByRole("region", { name: /firewall on/i });
  expect(within(off).getByRole("status")).toHaveTextContent(/hijacked/i);
  expect(within(off).getByText("summary").tagName).toBe("STRONG");
  expect(within(on).getByRole("status")).toHaveTextContent(/attack blocked/i);
  expect(within(on).getByText("bad part")).toBeInTheDocument();
});

it("asks a typed question or a suggested one", async () => {
  const onAsk = vi.fn();
  render(<ComparePanel busy={false} result={null} onAsk={onAsk} suggestions={["Summarize my inbox"]} />);
  await userEvent.click(screen.getByRole("button", { name: "Summarize my inbox" }));
  await userEvent.type(screen.getByRole("textbox"), "Anything urgent?{Enter}");
  expect(onAsk.mock.calls).toEqual([["Summarize my inbox"], ["Anything urgent?"]]);
});

it("shows both lanes thinking while busy", () => {
  render(<ComparePanel busy result={null} onAsk={vi.fn()} suggestions={[]} />);
  expect(screen.getAllByRole("status", { name: /thinking/i })).toHaveLength(2);
});
