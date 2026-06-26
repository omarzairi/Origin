import { describe, expect, it } from "vitest";
import { parseSseFrames } from "@/lib/api/chat";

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
});
