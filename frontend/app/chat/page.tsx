"use client";

import { useState } from "react";
import Link from "next/link";
import { FileText, Send } from "lucide-react";
import { TopNav } from "@/app/components/top-nav";
import { Button } from "@/components/ui/button";
import { Orb } from "@/components/orb/Orb";
import { streamChat } from "@/lib/api/chat";
import type { Citation } from "@/lib/api/types";

let turnSeq = 0;

type Turn = {
  id: number;
  question: string;
  answer: string;
  citations: Citation[];
  streaming: boolean;
};

export default function ChatPage() {
  const [turns, setTurns] = useState<Turn[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const empty = turns.length === 0;

  function patch(id: number, change: Partial<Turn>) {
    setTurns((all) => all.map((t) => (t.id === id ? { ...t, ...change } : t)));
  }

  async function run() {
    const question = input.trim();
    if (!question || busy) return;
    setInput("");
    setError(null);
    setBusy(true);
    const id = ++turnSeq;
    setTurns((all) => [
      ...all,
      { id, question, answer: "", citations: [], streaming: true },
    ]);

    try {
      await streamChat(question, {
        onSources: (citations) => patch(id, { citations }),
        onToken: (token) => setTurns((all) =>
          all.map((t) => (t.id === id ? { ...t, answer: t.answer + token } : t)),
        ),
        onError: (message) => setError(message),
      });
    } finally {
      patch(id, { streaming: false });
      setBusy(false);
    }
  }

  return (
    <div className="flex h-screen flex-col bg-canvas">
      <TopNav />
      <div className="flex-1 overflow-auto px-5 py-8 md:px-8">
        {empty ? (
          <div className="mx-auto flex h-full max-w-md flex-col items-center justify-center gap-5 text-center">
            <Orb size={140} intensity={busy ? "active" : "idle"} />
            <div>
              <h1 className="text-2xl font-semibold tracking-tight text-fg">
                Ask your knowledge base
              </h1>
              <p className="mt-2 text-sm leading-relaxed text-fg-muted">
                Answers are grounded in your documents, with citations you can open.
              </p>
            </div>
          </div>
        ) : (
          <div className="mx-auto max-w-2xl space-y-6">
            {turns.map((turn) => (
              <div key={turn.id} className="space-y-3">
                <div className="flex justify-end">
                  <p className="max-w-[80%] rounded-2xl rounded-br-md bg-accent px-4 py-2.5 text-sm font-medium text-accent-fg">
                    {turn.question}
                  </p>
                </div>
                <div className="rounded-2xl rounded-bl-md border border-line bg-surface px-5 py-4 shadow-sm">
                  {turn.streaming && (
                    <div className="mb-3 flex items-center gap-2.5">
                      <Orb size={34} intensity="active" />
                      {turn.answer === "" && (
                        <span className="text-sm text-fg-muted">Thinking…</span>
                      )}
                    </div>
                  )}
                  {turn.answer !== "" && (
                    <p className="whitespace-pre-wrap text-sm leading-relaxed text-fg">
                      {turn.answer}
                      {turn.streaming && (
                        <span className="ml-0.5 inline-block h-4 w-1.5 animate-pulse bg-accent align-middle" />
                      )}
                    </p>
                  )}
                  {turn.citations.length > 0 && (
                    <div className="mt-4 space-y-2 border-t border-line pt-3">
                      {turn.citations.map((c, i) => (
                        <Link
                          key={i}
                          href="/knowledge"
                          className="block rounded-lg bg-surface-2 px-3 py-2 transition-colors hover:bg-line"
                        >
                          <span className="inline-flex items-center gap-1.5 text-xs font-medium text-accent-strong">
                            <FileText size={11} strokeWidth={2} />
                            {c.filename ?? "source"} · {c.score.toFixed(3)}
                          </span>
                          <span className="mt-1 block text-xs leading-relaxed text-fg-muted">
                            {c.snippet}
                          </span>
                        </Link>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      <div className="border-t border-line bg-canvas/80 px-5 py-4 backdrop-blur-md md:px-8">
        {error && <p className="mx-auto mb-2 max-w-2xl text-sm text-down">{error}</p>}
        <div className="mx-auto flex max-w-2xl items-center gap-3">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && !busy && run()}
            placeholder="Ask across your documents…"
            className="flex-1 rounded-lg border border-line bg-surface px-4 py-2.5 text-sm text-fg shadow-xs placeholder:text-fg-faint focus:border-accent/40 focus:outline-none focus:ring-2 focus:ring-accent/20"
          />
          <Button
            size="icon"
            onClick={run}
            disabled={!input.trim() || busy}
            aria-label="Ask"
            className="h-10 w-10 flex-shrink-0"
          >
            <Send size={16} strokeWidth={2} />
          </Button>
        </div>
      </div>
    </div>
  );
}
