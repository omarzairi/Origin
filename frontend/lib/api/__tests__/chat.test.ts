import { afterEach, describe, expect, it, vi } from "vitest";
import { parseSseFrames, streamChat } from "@/lib/api/chat";

afterEach(() => vi.restoreAllMocks());

describe("parseSseFrames", () => {
  it("parses a single complete frame and leaves empty rest", () => {
    const buf = 'event: token\ndata: "Hi"\n\n';
    const { frames, rest } = parseSseFrames(buf);
    expect(frames).toEqual([{ event: "token", data: "Hi" }]);
    expect(rest).toBe("");
  });

  it("retains an incomplete trailing frame in rest", () => {
    const buf = 'event: token\ndata: "Hi"\n\nevent: tok';
    const { frames, rest } = parseSseFrames(buf);
    expect(frames).toEqual([{ event: "token", data: "Hi" }]);
    expect(rest).toBe("event: tok");
  });

  it("parses multiple frames including sources and done", () => {
    const buf =
      'event: sources\ndata: [{"file_id":"f1","filename":"a.md","snippet":"x","score":0.9}]\n\n' +
      'event: token\ndata: "He"\n\nevent: done\ndata: {}\n\n';
    const { frames } = parseSseFrames(buf);
    expect(frames[0]).toEqual({
      event: "sources",
      data: [{ file_id: "f1", filename: "a.md", snippet: "x", score: 0.9 }],
    });
    expect(frames[1]).toEqual({ event: "token", data: "He" });
    expect(frames[2]).toEqual({ event: "done", data: {} });
  });

  it("skips a frame with no data line instead of throwing", () => {
    const { frames, rest } = parseSseFrames("event: ping\n\n");
    expect(frames).toEqual([]);
    expect(rest).toBe("");
  });
});

describe("streamChat", () => {
  it("reports onError when the reader rejects mid-stream", async () => {
    const res = {
      ok: true,
      body: {
        getReader: () => ({ read: () => Promise.reject(new Error("network drop")) }),
      },
    };
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => res as unknown as Response),
    );
    const onError = vi.fn();
    await streamChat("hi", { onError });
    expect(onError).toHaveBeenCalledWith("Stream interrupted");
  });

  it("swallows an AbortError mid-stream without calling onError", async () => {
    const res = {
      ok: true,
      body: {
        getReader: () => ({
          read: () => Promise.reject(new DOMException("aborted", "AbortError")),
        }),
      },
    };
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => res as unknown as Response),
    );
    const onError = vi.fn();
    await streamChat("hi", { onError });
    expect(onError).not.toHaveBeenCalled();
  });
});
