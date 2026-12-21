import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { vi } from "vitest";
import SettingsForm from "./SettingsForm";

const s = { low: 0.2, high: 0.9, judge_enabled: true, on_classifier_error: "BLOCK" as const, on_judge_error: "FLAG" as const, store_content: false };

it("saves edited thresholds as numbers", async () => {
  const onSave = vi.fn();
  render(<SettingsForm settings={s} isAdmin onSave={onSave} />);
  const low = screen.getByLabelText(/low threshold/i);
  await userEvent.clear(low);
  await userEvent.type(low, "0.1");
  await userEvent.click(screen.getByRole("button", { name: /save/i }));
  expect(onSave).toHaveBeenCalledWith(expect.objectContaining({ low: 0.1, high: 0.9 }));
});

it("is read-only for members", () => {
  render(<SettingsForm settings={s} isAdmin={false} onSave={vi.fn()} />);
  expect(screen.getByLabelText(/low threshold/i)).toBeDisabled();
  expect(screen.queryByRole("button", { name: /save/i })).toBeNull();
});
