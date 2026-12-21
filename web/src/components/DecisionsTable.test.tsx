import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { vi } from "vitest";
import type { Decision } from "../api";
import DecisionsTable from "./DecisionsTable";

const d: Decision = {
  id: 3, created_at: "2026-12-21T10:00:00", origin: "api", source: "email", tool_name: "read_email", verdict: "BLOCK",
  latency_ms: 200, judge_used: false, judge_unavailable: false, content_preview: "hi", feedback: null, segments: [],
};

it("opens a decision from its row or its Details button, but not from the feedback buttons", async () => {
  const onOpen = vi.fn(), onFeedback = vi.fn();
  render(<DecisionsTable decisions={[d]} onFeedback={onFeedback} onOpen={onOpen} />);
  await userEvent.click(screen.getByText("read_email"));
  await userEvent.click(screen.getByRole("button", { name: "Details" }));
  await userEvent.click(screen.getByRole("button", { name: "False positive" }));
  expect(onOpen).toHaveBeenCalledTimes(2);
  expect(onFeedback).toHaveBeenCalledWith(3, "false_positive");
});
