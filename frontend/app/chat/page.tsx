"use client";

import { useState } from "react";
import { Send, FileText, MessageSquare } from "lucide-react";
import { TopNav } from "@/app/components/top-nav";
import { Button } from "@/components/ui/button";

const SUGGESTIONS = [
  "What were the main decisions in Sprint 14 planning?",
  "Find all open tickets related to the auth middleware",
  "Summarize the Q3 notification system PRD",
];

type Message = {
  id: number;
  role: "user" | "assistant";
  content: string;
  sources?: { name: string }[];
};

const DEMO_REPLY: Message = {
  id: 2,
  role: "assistant",
  content:
    "In Sprint 14 planning (Jun 17), the team committed 14 points across 7 tickets, prioritizing the notification system and the auth-middleware refactor. The sprint goal was to ship user notifications end-to-end.",
  sources: [{ name: "Sprint 14 Planning · transcript" }, { name: "Q3 PRD — Notifications" }],
};

export default function ChatPage() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const empty = messages.length === 0;

  function send(text?: string) {
    const q = text ?? input.trim();
    if (!q) return;
    setMessages((m) => [...m, { id: Date.now(), role: "user", content: q }]);
    setInput("");
    setLoading(true);
    setTimeout(() => {
      setMessages((m) => [...m, { ...DEMO_REPLY, id: Date.now() + 1 }]);
      setLoading(false);
    }, 1100);
  }

  return (
    <div className="flex h-screen flex-col bg-canvas">
      <TopNav />

      <div className="flex-1 overflow-auto px-5 py-8 md:px-8">
        {empty ? (
          <div className="mx-auto flex h-full max-w-md flex-col items-center justify-center gap-7 text-center">
            <span className="flex h-12 w-12 items-center justify-center rounded-xl bg-accent-soft text-accent-strong">
              <MessageSquare size={22} strokeWidth={1.9} />
            </span>
            <div>
              <h1 className="text-2xl font-semibold tracking-tight text-fg">Ask your knowledge base</h1>
              <p className="mt-2 text-sm leading-relaxed text-fg-muted">
                Query across documents, meeting transcripts, and sprint history. Answers come back
                with cited sources.
              </p>
            </div>
            <div className="flex w-full flex-col gap-2.5">
              {SUGGESTIONS.map((s) => (
                <button
                  key={s}
                  onClick={() => send(s)}
                  className="rounded-lg border border-line bg-surface px-4 py-3 text-left text-sm text-fg-muted shadow-xs transition-all hover:border-line-strong hover:text-fg hover:shadow-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/50"
                >
                  {s}
                </button>
              ))}
            </div>
          </div>
        ) : (
          <div className="mx-auto max-w-2xl space-y-6">
            {messages.map((msg) =>
              msg.role === "user" ? (
                <div key={msg.id} className="flex justify-end">
                  <p className="max-w-[80%] rounded-2xl rounded-br-md bg-accent px-4 py-2.5 text-sm font-medium text-accent-fg">
                    {msg.content}
                  </p>
                </div>
              ) : (
                <div key={msg.id} className="max-w-[88%] space-y-3">
                  <div className="rounded-2xl rounded-bl-md border border-line bg-surface px-5 py-4 text-sm leading-relaxed text-fg shadow-sm">
                    {msg.content}
                  </div>
                  {msg.sources && (
                    <div className="flex flex-wrap gap-2">
                      {msg.sources.map((src) => (
                        <span
                          key={src.name}
                          className="inline-flex items-center gap-1.5 rounded-md border border-line bg-surface px-2.5 py-1 text-xs text-fg-muted"
                        >
                          <FileText size={11} strokeWidth={2} className="text-fg-faint" />
                          {src.name}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              ),
            )}
            {loading && (
              <div className="flex gap-1.5 px-5 py-4">
                <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-fg-faint [animation-delay:0ms]" />
                <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-fg-faint [animation-delay:150ms]" />
                <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-fg-faint [animation-delay:300ms]" />
              </div>
            )}
          </div>
        )}
      </div>

      <div className="border-t border-line bg-canvas/80 px-5 py-4 backdrop-blur-md md:px-8">
        <div className="mx-auto flex max-w-2xl items-center gap-3">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && send()}
            placeholder="Ask about your docs, meetings, or sprint history…"
            className="flex-1 rounded-lg border border-line bg-surface px-4 py-2.5 text-sm text-fg shadow-xs placeholder:text-fg-faint focus:border-accent/40 focus:outline-none focus:ring-2 focus:ring-accent/20"
          />
          <Button
            size="icon"
            onClick={() => send()}
            disabled={!input.trim() || loading}
            aria-label="Send message"
            className="h-10 w-10 flex-shrink-0"
          >
            <Send size={16} strokeWidth={2} />
          </Button>
        </div>
      </div>
    </div>
  );
}
