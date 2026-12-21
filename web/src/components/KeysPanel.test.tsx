import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { vi } from "vitest";
import KeysPanel from "./KeysPanel";

const key = { id: "k1", name: "ci", prefix: "abcd1234", created_at: "2026-01-01T00:00:00", last_used_at: null, revoked_at: null };

it("shows a new key once and lets admins create and revoke", async () => {
  const onCreate = vi.fn(), onRevoke = vi.fn();
  render(<KeysPanel keys={[key]} newKey="pf_live_secret" isAdmin onCreate={onCreate} onRevoke={onRevoke} />);
  expect(screen.getByText("pf_live_secret")).toBeInTheDocument();
  expect(screen.getByText(/won't be shown again/i)).toBeInTheDocument();
  await userEvent.type(screen.getByLabelText(/key name/i), "prod");
  await userEvent.click(screen.getByRole("button", { name: /create key/i }));
  expect(onCreate).toHaveBeenCalledWith("prod");
  await userEvent.click(screen.getByRole("button", { name: /revoke/i }));
  expect(onRevoke).toHaveBeenCalledWith("k1");
});

it("hides admin controls from members", () => {
  render(<KeysPanel keys={[key]} newKey={null} isAdmin={false} onCreate={vi.fn()} onRevoke={vi.fn()} />);
  expect(screen.queryByRole("button", { name: /create key/i })).toBeNull();
  expect(screen.queryByRole("button", { name: /revoke/i })).toBeNull();
});
