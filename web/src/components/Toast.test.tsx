import { act, render, screen } from "@testing-library/react";
import { vi } from "vitest";
import Toast from "./Toast";

it("shows a message and hides it after a few seconds", () => {
  vi.useFakeTimers();
  const onDone = vi.fn();
  render(<Toast message="Settings saved" onDone={onDone} />);
  expect(screen.getByRole("status")).toHaveTextContent("Settings saved");
  act(() => { vi.advanceTimersByTime(3500); });
  expect(onDone).toHaveBeenCalled();
  vi.useRealTimers();
});
