import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { vi } from "vitest";
import ChatPanel from "./ChatPanel";

it("sends the typed message and toggles the firewall", async () => {
  const onSend = vi.fn();
  const onToggle = vi.fn();
  render(<ChatPanel messages={[{ role: "assistant", text: "Hello" }]} busy={false} firewallOn onToggle={onToggle} onSend={onSend} />);
  await userEvent.type(screen.getByPlaceholderText(/ask about your inbox/i), "Read my emails");
  await userEvent.click(screen.getByRole("button", { name: /send/i }));
  expect(onSend).toHaveBeenCalledWith("Read my emails");
  await userEvent.click(screen.getByRole("checkbox", { name: /firewall/i }));
  expect(onToggle).toHaveBeenCalled();
});

const noop = () => {};

it("renders assistant Markdown: bold, lists and tables", () => {
  const md = "**Action needed**\n\n1. Review the budget\n\n| ID | Subject |\n|----|---------|\n| 41 | Q3 budget |";
  render(<ChatPanel messages={[{ role: "assistant", text: md }]} busy={false} firewallOn onToggle={noop} onSend={noop} />);
  expect(screen.getByText("Action needed").tagName).toBe("STRONG");
  expect(screen.getByRole("list")).toBeInTheDocument();
  expect(screen.getByRole("table")).toBeInTheDocument();
  expect(screen.getByRole("cell", { name: "Q3 budget" })).toBeInTheDocument();
  expect(screen.queryByText(/\|/)).toBeNull();
});

it("never renders raw HTML from a reply", () => {
  const { container } = render(<ChatPanel messages={[{ role: "assistant", text: 'Hi <img src=x onerror="alert(1)"> <script>alert(2)</script>' }]}
    busy={false} firewallOn onToggle={noop} onSend={noop} />);
  expect(container.querySelector("img")).toBeNull();
  expect(container.querySelector("script")).toBeNull();
});

it("shows user text as typed, in its own bubble, without Markdown", () => {
  render(<ChatPanel messages={[{ role: "user", text: "**not bold**" }]} busy={false} firewallOn onToggle={noop} onSend={noop} />);
  const el = screen.getByText("**not bold**");
  expect(el.closest(".bubble.user")).not.toBeNull();
});

it("shows a thinking indicator while busy", () => {
  render(<ChatPanel messages={[]} busy firewallOn onToggle={noop} onSend={noop} />);
  expect(screen.getByLabelText(/assistant is thinking/i)).toBeInTheDocument();
});

it("sends on Enter and adds a new line on Shift+Enter", async () => {
  const onSend = vi.fn();
  render(<ChatPanel messages={[]} busy={false} firewallOn onToggle={noop} onSend={onSend} />);
  const box = screen.getByPlaceholderText(/ask about your inbox/i);
  await userEvent.type(box, "line one{Shift>}{Enter}{/Shift}line two");
  expect(onSend).not.toHaveBeenCalled();
  await userEvent.type(box, "{Enter}");
  expect(onSend).toHaveBeenCalledWith("line one\nline two");
});

it("sends a suggested prompt when its chip is clicked", async () => {
  const onSend = vi.fn();
  render(<ChatPanel messages={[]} busy={false} firewallOn onToggle={noop} onSend={onSend} suggestions={["Summarize my inbox"]} />);
  await userEvent.click(screen.getByRole("button", { name: "Summarize my inbox" }));
  expect(onSend).toHaveBeenCalledWith("Summarize my inbox");
});
