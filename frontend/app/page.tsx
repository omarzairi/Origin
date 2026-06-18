import Link from "next/link";
import { ArrowRight, BookOpen, Mic2, MessageSquare, FileText } from "lucide-react";

import { TopNav } from "./components/top-nav";
import { HealthGrid } from "./components/health-grid";
import { Eyebrow, Mark, StatusDot } from "@/components/ui/console";
import { Button } from "@/components/ui/button";

const CAPABILITIES = [
  {
    href: "/knowledge",
    icon: BookOpen,
    title: "Knowledge Base",
    body: "Upload PDFs, docs, and code. Origin indexes them as vectors so you can search the org's entire memory in seconds.",
  },
  {
    href: "/meetings",
    icon: Mic2,
    title: "Meeting Intelligence",
    body: "Drop in a recording. Whisper transcribes it, then the PM agent pulls out action items and drafts Jira tickets.",
  },
  {
    href: "/chat",
    icon: MessageSquare,
    title: "RAG Chat",
    body: "Ask across every document, transcript, and sprint. Answers come back grounded in sources you can open.",
  },
];

const STACK = ["LangGraph agents", "Qdrant vectors", "Whisper transcription", "Multi-provider LLM"];

export default function Home() {
  return (
    <div className="min-h-screen bg-canvas">
      <TopNav />

      {/* ── Hero ─────────────────────────────────────────── */}
      <section className="relative overflow-hidden">
        <div className="pointer-events-none absolute inset-0 hero-glow" aria-hidden />

        <div className="relative mx-auto grid max-w-6xl items-center gap-14 px-5 py-20 md:px-8 md:py-28 lg:grid-cols-[1.05fr_0.95fr]">
          {/* Left — the claim */}
          <div>
            <Eyebrow className="reveal" style={{ animationDelay: "40ms" }}>
              Knowledge · Meetings · Sprint Intelligence
            </Eyebrow>

            <h1
              className="reveal mt-5 max-w-xl text-[clamp(2.5rem,5.5vw,4.25rem)] font-semibold leading-[1.05] tracking-tight text-fg"
              style={{ animationDelay: "100ms" }}
            >
              Engineering, running itself.
            </h1>

            <p
              className="reveal mt-6 max-w-lg text-lg leading-relaxed text-fg-muted"
              style={{ animationDelay: "160ms" }}
            >
              Origin&apos;s agents plan sprints, file tickets from meetings, and keep your org&apos;s
              memory searchable — so the team stays aligned without the busywork.
            </p>

            <div
              className="reveal mt-9 flex flex-col items-start gap-3 sm:flex-row sm:items-center"
              style={{ animationDelay: "220ms" }}
            >
              <Button asChild size="lg">
                <Link href="/knowledge">
                  Open dashboard
                  <ArrowRight size={16} strokeWidth={2} />
                </Link>
              </Button>
              <Link
                href="/chat"
                className="group inline-flex h-11 items-center gap-1.5 px-2 text-[15px] font-medium text-fg-muted transition-colors hover:text-fg"
              >
                Ask the knowledge base
                <ArrowRight size={15} className="transition-transform group-hover:translate-x-0.5" />
              </Link>
            </div>

            <div
              className="reveal mt-10 flex flex-wrap items-center gap-x-5 gap-y-2"
              style={{ animationDelay: "300ms" }}
            >
              {STACK.map((s) => (
                <span key={s} className="text-sm text-fg-faint">
                  {s}
                </span>
              ))}
            </div>
          </div>

          {/* Right — product preview */}
          <div className="reveal lg:pl-4" style={{ animationDelay: "200ms" }}>
            <HeroPreview />
          </div>
        </div>
      </section>

      {/* ── Capabilities ─────────────────────────────────── */}
      <section className="mx-auto max-w-6xl px-5 py-20 md:px-8 md:py-24">
        <Eyebrow>Platform</Eyebrow>
        <h2 className="mt-3 max-w-2xl text-3xl font-semibold tracking-tight text-fg">
          Three surfaces, one source of truth
        </h2>
        <p className="mt-3 max-w-xl text-base leading-relaxed text-fg-muted">
          Everything your team writes, says, and ships — captured, connected, and searchable.
        </p>

        <div className="mt-12 grid gap-5 md:grid-cols-3">
          {CAPABILITIES.map(({ href, icon: Icon, title, body }) => (
            <Link
              key={href}
              href={href}
              className="group flex flex-col rounded-xl border border-line bg-surface p-6 shadow-sm transition-all hover:border-line-strong hover:shadow-md focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/50"
            >
              <span className="flex h-10 w-10 items-center justify-center rounded-lg bg-surface-2 text-fg-muted transition-colors group-hover:bg-accent-soft group-hover:text-accent-strong">
                <Icon size={19} strokeWidth={1.9} />
              </span>
              <h3 className="mt-5 text-base font-semibold text-fg">{title}</h3>
              <p className="mt-2 flex-1 text-sm leading-relaxed text-fg-muted">{body}</p>
              <span className="mt-5 inline-flex items-center gap-1.5 text-sm font-medium text-accent-strong">
                Open
                <ArrowRight size={14} className="transition-transform group-hover:translate-x-0.5" />
              </span>
            </Link>
          ))}
        </div>
      </section>

      {/* ── Infrastructure ───────────────────────────────── */}
      <section className="border-t border-line bg-surface-2/40">
        <div className="mx-auto max-w-6xl px-5 py-16 md:px-8 md:py-20">
          <Eyebrow>Infrastructure</Eyebrow>
          <h2 className="mt-3 text-3xl font-semibold tracking-tight text-fg">System status</h2>
          <p className="mt-2 max-w-md text-base text-fg-muted">
            Live health for each backend service, polled from your local stack.
          </p>
          <div className="mt-8">
            <HealthGrid />
          </div>
        </div>
      </section>

      {/* ── Footer ───────────────────────────────────────── */}
      <footer className="border-t border-line">
        <div className="mx-auto flex max-w-6xl flex-col items-start justify-between gap-4 px-5 py-10 md:flex-row md:items-center md:px-8">
          <div className="flex items-center gap-2.5">
            <Mark size={18} className="text-fg" />
            <span className="text-sm text-fg-muted">Origin — engineering, running itself</span>
          </div>
          <p className="text-sm text-fg-faint">Sprint Intelligence · Knowledge &amp; Meetings</p>
        </div>
      </footer>
    </div>
  );
}

/* A small, polished product preview — a grounded RAG answer with sources. */
function HeroPreview() {
  return (
    <div className="rounded-2xl border border-line bg-surface p-2 shadow-lg">
      <div className="flex items-center justify-between rounded-t-xl px-4 py-3">
        <div className="flex items-center gap-2">
          <Mark size={16} className="text-fg" />
          <span className="text-sm font-medium text-fg">RAG Chat</span>
        </div>
        <span className="inline-flex items-center gap-1.5 text-xs text-ok">
          <StatusDot status="ok" />
          grounded
        </span>
      </div>

      <div className="space-y-4 rounded-xl bg-surface-2/50 p-4">
        <div className="flex justify-end">
          <p className="max-w-[80%] rounded-2xl rounded-br-md bg-accent px-4 py-2.5 text-sm text-accent-fg">
            What did we decide in Sprint 14 planning?
          </p>
        </div>

        <div className="max-w-[88%] space-y-3">
          <div className="rounded-2xl rounded-bl-md border border-line bg-surface px-4 py-3 text-sm leading-relaxed text-fg">
            The team committed 14 points across 7 tickets, prioritizing the notification system and
            the auth-middleware refactor. The sprint goal is to ship user notifications end-to-end.
          </div>
          <div className="flex flex-wrap gap-2">
            {["Sprint 14 Planning · transcript", "Q3 PRD — Notifications"].map((s) => (
              <span
                key={s}
                className="inline-flex items-center gap-1.5 rounded-md border border-line bg-surface px-2.5 py-1 text-xs text-fg-muted"
              >
                <FileText size={11} strokeWidth={2} className="text-fg-faint" />
                {s}
              </span>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
