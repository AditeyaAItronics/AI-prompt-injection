import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError, apiFetch, errorMessage, visitorId } from "./api";

afterEach(() => vi.restoreAllMocks());

describe("apiFetch", () => {
  it("sends JSON with the bearer token and returns parsed JSON", async () => {
    const spy = vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify({ ok: true }), { status: 200 }));
    const out = await apiFetch<{ ok: boolean }>("/x", { method: "POST", body: { a: 1 }, token: "tok" });
    expect(out.ok).toBe(true);
    const [, init] = spy.mock.calls[0];
    expect((init!.headers as Record<string, string>)["Authorization"]).toBe("Bearer tok");
    expect(init!.body).toBe('{"a":1}');
  });

  it("throws ApiError with the server's detail", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify({ detail: "nope" }), { status: 403 }));
    await expect(apiFetch("/x")).rejects.toEqual(new ApiError(403, "nope"));
  });
});

it("visitorId is stable", () => {
  expect(visitorId()).toBe(visitorId());
});

it("errorMessage uses the API's message, otherwise the fallback", () => {
  expect(errorMessage(new ApiError(429, "slow down"), "x")).toBe("slow down");
  expect(errorMessage(new TypeError("Failed to fetch"), "Request failed")).toBe("Request failed");
});
