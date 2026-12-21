import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { vi } from "vitest";
import { decisionsQuery, EMPTY_FILTERS } from "../decisionFilters";
import DecisionFilters from "./DecisionFilters";

it("builds the query string from the filters, skipping empty ones", () => {
  expect(decisionsQuery(EMPTY_FILTERS)).toBe("");
  expect(decisionsQuery({ ...EMPTY_FILTERS, verdict: "BLOCK", q: "forward all", days: "7" })).toBe("?verdict=BLOCK&q=forward+all&days=7");
});

it("reports each change", async () => {
  const onChange = vi.fn();
  render(<DecisionFilters filters={EMPTY_FILTERS} onChange={onChange} />);
  await userEvent.selectOptions(screen.getByLabelText("Verdict"), "FLAG");
  expect(onChange).toHaveBeenLastCalledWith({ ...EMPTY_FILTERS, verdict: "FLAG" });
  await userEvent.selectOptions(screen.getByLabelText("Source"), "playground");
  expect(onChange).toHaveBeenLastCalledWith({ ...EMPTY_FILTERS, origin: "playground" });
});
