import { afterEach, describe, expect, it, vi } from "vitest";
import { listDocuments, search } from "@/lib/api/knowledge";

afterEach(() => vi.restoreAllMocks());

describe("knowledge client", () => {
  it("listDocuments unwraps the documents array and sends org_id", async () => {
    const fetchMock = vi.fn<typeof fetch>(
      async () => new Response(JSON.stringify({ documents: [{ file_id: "f1" }] }), { status: 200 }),
    );
    vi.stubGlobal("fetch", fetchMock);
    const docs = await listDocuments("default");
    expect(docs).toEqual([{ file_id: "f1" }]);
    expect(fetchMock.mock.calls[0][0]).toContain("/api/v1/documents?org_id=default");
  });

  it("search unwraps matches and encodes the query", async () => {
    const fetchMock = vi.fn<typeof fetch>(
      async () => new Response(JSON.stringify({ matches: [{ id: "m1" }] }), { status: 200 }),
    );
    vi.stubGlobal("fetch", fetchMock);
    const matches = await search("hello world");
    expect(matches).toEqual([{ id: "m1" }]);
    expect(fetchMock.mock.calls[0][0]).toContain("query=hello%20world");
  });
});
