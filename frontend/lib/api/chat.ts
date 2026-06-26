import { AI_BASE } from "@/lib/api/client";
import type { Citation } from "@/lib/api/types";

export type SseFrame =
  | { event: "sources"; data: Citation[] }
  | { event: "token"; data: string }
  | { event: "done"; data: unknown }
  | { event: "error"; data: string };

/** Split a buffer into complete SSE frames; returns parsed frames + the incomplete tail. */
export function parseSseFrames(buffer: string): { frames: SseFrame[]; rest: string } {
  const frames: SseFrame[] = [];
  const parts = buffer.split("\n\n");
  const rest = parts.pop() ?? "";
  for (const part of parts) {
    if (!part.trim()) continue;
    let event = "message";
    let data = "";
    for (const line of part.split("\n")) {
      if (line.startsWith("event:")) event = line.slice(6).trim();
      else if (line.startsWith("data:")) data += line.slice(5).trim();
    }
    if (!data) continue;
    frames.push({ event, data: JSON.parse(data) } as SseFrame);
  }
  return { frames, rest };
}

export interface ChatHandlers {
  onSources?: (citations: Citation[]) => void;
  onToken?: (token: string) => void;
  onError?: (message: string) => void;
  signal?: AbortSignal;
}

/** Stream a grounded answer from ai-orchestrator, dispatching parsed SSE frames. */
export async function streamChat(
  question: string,
  handlers: ChatHandlers = {},
  orgId = "default",
): Promise<void> {
  let res: Response;
  try {
    res = await fetch(`${AI_BASE}/api/v1/agents/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ org_id: orgId, question }),
      signal: handlers.signal,
    });
  } catch {
    handlers.onError?.("Cannot reach the assistant");
    return;
  }
  if (!res.ok) {
    handlers.onError?.(`Request failed: ${res.status} ${res.statusText}`);
    return;
  }
  if (!res.body) {
    handlers.onError?.("No response body");
    return;
  }
  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  try {
    for (;;) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const { frames, rest } = parseSseFrames(buffer);
      buffer = rest;
      for (const frame of frames) {
        if (frame.event === "sources") handlers.onSources?.(frame.data);
        else if (frame.event === "token") handlers.onToken?.(frame.data);
        else if (frame.event === "error") handlers.onError?.(frame.data);
      }
    }
  } catch (err) {
    if (!(err instanceof DOMException && err.name === "AbortError")) {
      handlers.onError?.("Stream interrupted");
    }
  }
}
