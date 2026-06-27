import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError, apiFetch } from "@/lib/api/client";

afterEach(() => vi.restoreAllMocks());

describe("apiFetch", () => {
  it("returns parsed JSON on ok", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => new Response(JSON.stringify({ hello: "world" }), { status: 200 })),
    );
    const out = await apiFetch<{ hello: string }>("http://x", "/p");
    expect(out).toEqual({ hello: "world" });
  });

  it("throws ApiError with detail on non-ok", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => new Response(JSON.stringify({ detail: "boom" }), { status: 502 })),
    );
    await expect(apiFetch("http://x", "/p")).rejects.toMatchObject({
      name: "ApiError",
      status: 502,
      detail: "boom",
    });
  });

  it("throws ApiError(0) on network failure", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => {
        throw new TypeError("Failed to fetch");
      }),
    );
    await expect(apiFetch("http://x", "/p")).rejects.toMatchObject({
      name: "ApiError",
      status: 0,
    });
  });
});
