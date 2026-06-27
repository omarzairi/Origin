"use client";

import { useState } from "react";
import { Loader2 } from "lucide-react";
import { Orb } from "@/components/orb/Orb";
import { TopNav } from "@/app/components/top-nav";
import { Eyebrow, Panel } from "@/components/ui/console";
import { Button } from "@/components/ui/button";
import { ApiError } from "@/lib/api/client";
import { planFromPrd } from "@/lib/api/agents";
import type { BacklogProposal } from "@/lib/api/types";

export default function PmPage() {
  const [prd, setPrd] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [proposal, setProposal] = useState<BacklogProposal | null>(null);

  async function run() {
    setLoading(true);
    setError(null);
    setProposal(null);
    try {
      setProposal(await planFromPrd({ prdText: prd }));
    } catch (e) {
      setError(e instanceof ApiError ? e.detail : "Planning failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen bg-canvas">
      <TopNav />
      <div className="mx-auto max-w-3xl space-y-6 px-5 py-10 md:px-8 md:py-12">
        <header>
          <Eyebrow>Product Planning</Eyebrow>
          <h1 className="mt-2 text-3xl font-semibold tracking-tight text-fg">PRD → Backlog</h1>
          <p className="mt-1.5 text-base text-fg-muted">
            Paste a PRD — the PM agent drafts epics, stories, and acceptance criteria for review.
          </p>
        </header>

        <Panel className="space-y-4 p-5">
          <textarea
            value={prd}
            onChange={(e) => setPrd(e.target.value)}
            rows={8}
            placeholder="Paste a product requirements document…"
            className="w-full resize-y rounded-lg border border-line bg-surface px-4 py-3 text-sm text-fg shadow-xs placeholder:text-fg-faint focus:border-accent/40 focus:outline-none focus:ring-2 focus:ring-accent/20"
          />
          <Button onClick={run} disabled={loading || !prd.trim()}>
            {loading ? <Loader2 size={15} className="animate-spin" /> : null}
            Generate backlog
          </Button>
        </Panel>

        {loading && (
          <div className="flex flex-col items-center gap-3 py-6">
            <Orb size={84} intensity="active" />
            <p className="text-sm text-fg-muted">Drafting the backlog…</p>
          </div>
        )}

        {error && (
          <div className="rounded-lg border border-down/30 bg-down/10 px-4 py-3 text-sm text-down">
            {error}
          </div>
        )}

        {proposal && (
          <div className="space-y-5">
            <p className="text-sm text-fg-muted">
              {proposal.requirement_count} requirements · {(proposal.epics ?? []).length} epics
            </p>
            {(proposal.epics ?? []).map((epic, i) => (
              <Panel key={i} className="space-y-4 p-5">
                <div>
                  <h2 className="text-lg font-semibold text-fg">{epic.title}</h2>
                  {epic.description && (
                    <p className="mt-1 text-sm text-fg-muted">{epic.description}</p>
                  )}
                </div>
                <div className="space-y-4">
                  {(epic.stories ?? []).map((story, j) => (
                    <div key={j} className="rounded-lg border border-line bg-surface-2/40 p-4">
                      <p className="font-medium text-fg">{story.title}</p>
                      {story.description && (
                        <p className="mt-1 text-sm text-fg-muted">{story.description}</p>
                      )}
                      {(story.acceptance_criteria ?? []).length > 0 && (
                        <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-fg-muted">
                          {(story.acceptance_criteria ?? []).map((c, k) => (
                            <li key={k}>{c}</li>
                          ))}
                        </ul>
                      )}
                    </div>
                  ))}
                </div>
              </Panel>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
