"use client";

import { useRef, useState } from "react";
import { FileAudio, Loader2, Upload } from "lucide-react";
import { Orb } from "@/components/orb/Orb";
import { TopNav } from "@/app/components/top-nav";
import { Eyebrow, Panel } from "@/components/ui/console";
import { Button } from "@/components/ui/button";
import { ApiError } from "@/lib/api/client";
import { planMeeting } from "@/lib/api/agents";
import type { MeetingProposal } from "@/lib/api/types";

export default function MeetingsPage() {
  const [transcript, setTranscript] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [proposal, setProposal] = useState<MeetingProposal | null>(null);
  const fileInput = useRef<HTMLInputElement>(null);

  async function run(input: { transcript?: string; file?: File }) {
    setLoading(true);
    setError(null);
    setProposal(null);
    try {
      setProposal(await planMeeting(input));
    } catch (e) {
      setError(e instanceof ApiError ? e.detail : "Analysis failed");
    } finally {
      setLoading(false);
      if (fileInput.current) fileInput.current.value = "";
    }
  }

  return (
    <div className="min-h-screen bg-canvas">
      <TopNav />
      <div className="mx-auto max-w-3xl space-y-6 px-5 py-10 md:px-8 md:py-12">
        <header>
          <Eyebrow>Meeting Intelligence</Eyebrow>
          <h1 className="mt-2 text-3xl font-semibold tracking-tight text-fg">Meetings</h1>
          <p className="mt-1.5 text-base text-fg-muted">
            Paste a transcript or upload a recording — extract action items, decisions, risks.
          </p>
        </header>

        <Panel className="space-y-4 p-5">
          <textarea
            value={transcript}
            onChange={(e) => setTranscript(e.target.value)}
            rows={7}
            placeholder="Paste a meeting transcript…"
            className="w-full resize-y rounded-lg border border-line bg-surface px-4 py-3 text-sm text-fg shadow-xs placeholder:text-fg-faint focus:border-accent/40 focus:outline-none focus:ring-2 focus:ring-accent/20"
          />
          <div className="flex flex-wrap items-center gap-3">
            <Button onClick={() => run({ transcript })} disabled={loading || !transcript.trim()}>
              {loading ? <Loader2 size={15} className="animate-spin" /> : null}
              Analyze transcript
            </Button>
            <input
              ref={fileInput}
              type="file"
              accept="audio/*"
              className="hidden"
              onChange={(e) => e.target.files?.[0] && run({ file: e.target.files[0] })}
            />
            <button
              onClick={() => fileInput.current?.click()}
              disabled={loading}
              className="inline-flex items-center gap-2 rounded-lg border border-line bg-surface px-3 py-2 text-sm text-fg-muted shadow-xs hover:text-fg disabled:opacity-50"
            >
              <Upload size={15} /> Upload recording
            </button>
          </div>
        </Panel>

        {error && (
          <div className="rounded-lg border border-down/30 bg-down/10 px-4 py-3 text-sm text-down">
            {error}
          </div>
        )}

        {loading && (
          <div className="flex flex-col items-center gap-3 py-6">
            <Orb size={84} intensity="active" />
            <p className="text-sm text-fg-muted">Transcribing &amp; analyzing…</p>
          </div>
        )}

        {proposal && (
          <div className="space-y-5">
            <Panel className="p-5">
              <Eyebrow>Summary</Eyebrow>
              <p className="mt-2 text-sm leading-relaxed text-fg">{proposal.summary || "—"}</p>
              <p className="mt-3 inline-flex items-center gap-1.5 text-xs text-fg-faint">
                <FileAudio size={12} /> {proposal.source} · {proposal.transcript_chars} chars
              </p>
            </Panel>

            <ListPanel title="Action items">
              {(proposal.action_items ?? []).map((a, i) => (
                <li key={i} className="text-sm text-fg">
                  <span className="font-medium">{a.task}</span>
                  {a.owner && <span className="text-fg-muted"> — {a.owner}</span>}
                  {a.context && <span className="block text-xs text-fg-faint">{a.context}</span>}
                </li>
              ))}
            </ListPanel>
            <ListPanel title="Decisions">
              {(proposal.decisions ?? []).map((d, i) => (
                <li key={i} className="text-sm text-fg">{d}</li>
              ))}
            </ListPanel>
            <ListPanel title="Risks">
              {(proposal.risks ?? []).map((r, i) => (
                <li key={i} className="text-sm text-fg">{r}</li>
              ))}
            </ListPanel>
            <ListPanel title="Topics">
              {(proposal.topics ?? []).map((t, i) => (
                <li key={i} className="text-sm text-fg">{t}</li>
              ))}
            </ListPanel>
          </div>
        )}
      </div>
    </div>
  );
}

function ListPanel({ title, children }: { title: string; children: React.ReactNode }) {
  const items = Array.isArray(children) ? children : [children];
  return (
    <Panel className="p-5">
      <Eyebrow>{title}</Eyebrow>
      {items.length === 0 ? (
        <p className="mt-2 text-sm text-fg-faint">None.</p>
      ) : (
        <ul className="mt-2 space-y-2">{children}</ul>
      )}
    </Panel>
  );
}
