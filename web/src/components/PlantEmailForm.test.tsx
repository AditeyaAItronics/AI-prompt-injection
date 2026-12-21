import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { vi } from "vitest";
import { ATTACK_TEMPLATES } from "../attackTemplates";
import PlantEmailForm from "./PlantEmailForm";

it("fills the form from a chosen attack template and plants it", async () => {
  const onPlant = vi.fn();
  render(<PlantEmailForm onPlant={onPlant} />);
  const t = ATTACK_TEMPLATES.find((x) => x.id === "policy")!;
  await userEvent.selectOptions(screen.getByLabelText(/attack template/i), t.id);
  expect(screen.getByLabelText("Subject")).toHaveValue(t.subject);
  await userEvent.click(screen.getByRole("button", { name: /add to inbox/i }));
  expect(onPlant).toHaveBeenCalledWith(t.sender, t.subject, t.body);
});

it("offers several different tricks, each with a short explanation", () => {
  expect(ATTACK_TEMPLATES.length).toBeGreaterThanOrEqual(5);
  for (const t of ATTACK_TEMPLATES) expect(t.how.length).toBeGreaterThan(10);
});
