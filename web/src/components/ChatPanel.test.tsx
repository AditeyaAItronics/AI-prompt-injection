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
