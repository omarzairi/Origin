"use client";

import { useState } from "react";
import { FileText, Search, Send } from "lucide-react";
import { TopNav } from "@/app/components/top-nav";
import { Button } from "@/components/ui/button";
import { ApiError } from "@/lib/api/client";
import { search } from "@/lib/api/knowledge";
import type { SearchMatch } from "@/lib/api/types";

let turnSeq = 0;

type Turn = { id: number; query: string; matches: SearchMatch[] };

export default function ChatPage() {
  const [turns, setTurns] = useState<Turn[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const empty = turns.length === 0;

  async function run() {
    const q = input.trim();
    if (!q) return;
    setInput("");
    setLoading(true);
    setError(null);
    try {
      const matches = await search(q, "default", "documents", 5);
      setTurns((t) => [...t, { id: ++turnSeq, query: q, matches }]);
    } catch (e) {
      setError(e instanceof ApiError ? e.detail : "Search failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="flex h-screen flex-col bg-canvas">
      <TopNav />
      <div className="flex-1 overflow-auto px-5 py-8 md:px-8">
        {empty ? (
          loading ? (
            <div className="mx-auto flex h-full max-w-md flex-col items-center justify-center gap-5 text-center">
              <p className="text-sm text-fg-muted">Searching…</p>
            </div>
          ) : (
            <div className="mx-auto flex h-full max-w-md flex-col items-center justify-center gap-5 text-center">
              <span className="flex h-12 w-12 items-center justify-center rounded-xl bg-accent-soft text-accent-strong">
                <Search size={22} strokeWidth={1.9} />
              </span>
              <div>
                <h1 className="text-2xl font-semibold tracking-tight text-fg">Search your knowledge base</h1>
                <p className="mt-2 text-sm leading-relaxed text-fg-muted">
                  Retrieves the most relevant document chunks. (Synthesized answers come in a later release.)
                </p>
              </div>
            </div>
          )
        ) : (
          <div className="mx-auto max-w-2xl space-y-6">
            {turns.map((turn) => (
              <div key={turn.id} className="space-y-3">
                <div className="flex justify-end">
                  <p className="max-w-[80%] rounded-2xl rounded-br-md bg-accent px-4 py-2.5 text-sm font-medium text-accent-fg">
                    {turn.query}
                  </p>
                </div>
                <div className="space-y-2">
                  {(turn.matches ?? []).length === 0 && (
                    <p className="text-sm text-fg-muted">No relevant chunks found.</p>
                  )}
                  {(turn.matches ?? []).map((m) => (
                    <div key={m.id} className="rounded-2xl rounded-bl-md border border-line bg-surface px-5 py-4 shadow-sm">
                      <p className="text-sm leading-relaxed text-fg">{m.text}</p>
                      <p className="mt-2 inline-flex items-center gap-1.5 text-xs text-fg-faint">
                        <FileText size={11} strokeWidth={2} /> score {m.score?.toFixed(3) ?? "—"}
                      </p>
                    </div>
                  ))}
                </div>
              </div>
            ))}
            {loading && <p className="text-sm text-fg-muted">Searching…</p>}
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
            onKeyDown={(e) => e.key === "Enter" && !loading && run()}
            placeholder="Search across your documents…"
            className="flex-1 rounded-lg border border-line bg-surface px-4 py-2.5 text-sm text-fg shadow-xs placeholder:text-fg-faint focus:border-accent/40 focus:outline-none focus:ring-2 focus:ring-accent/20"
          />
          <Button size="icon" onClick={run} disabled={!input.trim() || loading} aria-label="Search" className="h-10 w-10 flex-shrink-0">
            <Send size={16} strokeWidth={2} />
          </Button>
        </div>
      </div>
    </div>
  );
}
