import { render, screen, within } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import Landing from "./Landing";

vi.mock("@clerk/react", () => ({
  Show: ({ when, children }: { when: string; children: React.ReactNode }) => (when === "signed-out" ? <>{children}</> : null),
}));

function renderLanding() {
  return render(<MemoryRouter><Landing /></MemoryRouter>);
}

describe("Landing", () => {
  it("leads with the headline and two clear actions", () => {
    renderLanding();
    expect(screen.getByRole("heading", { level: 1, name: /everything your agent reads gets inspected/i })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Open the playground" })).toHaveAttribute("href", "/playground");
    expect(screen.getByRole("link", { name: "Request access" })).toHaveAttribute("href", "/waitlist");
  });

  it("shows the inspected manifest with a stamp per item", () => {
    renderLanding();
    const manifest = screen.getByRole("list", { name: "Inspected items" });
    expect(within(manifest).getAllByText("PASSED")).toHaveLength(2);
    expect(within(manifest).getByText("HELD")).toBeInTheDocument();
  });

  it("explains the three checkpoints in order", () => {
    renderLanding();
    const how = screen.getByRole("region", { name: "How it works" });
    const steps = within(how).getAllByRole("listitem");
    expect(steps).toHaveLength(3);
    expect(steps[0]).toHaveTextContent(/receive/i);
    expect(steps[2]).toHaveTextContent(/release/i);
  });

  it("reports the measured results, including what they cost", () => {
    renderLanding();
    const results = screen.getByRole("region", { name: "Results" });
    expect(results).toHaveTextContent("47.8%");
    expect(results).toHaveTextContent("0 of 249");
    expect(results).toHaveTextContent(/utility/i);
    expect(results).toHaveTextContent(/false alarm/i);
  });

  it("links to the docs and SDK on GitHub", () => {
    renderLanding();
    expect(screen.getByRole("link", { name: "Docs" })).toHaveAttribute("href", expect.stringContaining("github.com/AditeyaAItronics/AI-prompt-injection"));
    expect(screen.getByRole("link", { name: "Python SDK" })).toHaveAttribute("href", expect.stringContaining("/sdk"));
  });
});
