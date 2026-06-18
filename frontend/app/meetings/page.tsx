import { Upload, Clock, Ticket, CheckCircle2, Loader2, Users, Calendar } from "lucide-react";
import { TopNav } from "@/app/components/top-nav";
import { Eyebrow, Panel } from "@/components/ui/console";
import { Button } from "@/components/ui/button";

const MEETINGS = [
  {
    id: 1,
    title: "Sprint 14 Planning",
    date: "Jun 17", time: "10:00 AM", duration: "58 min", participants: 6,
    transcribed: true, tickets: 7,
    summary: "Planned capacity, refined the backlog, and assigned 14 story points across 7 tickets.",
  },
  {
    id: 2,
    title: "PRD Review — Notification System",
    date: "Jun 16", time: "2:30 PM", duration: "34 min", participants: 4,
    transcribed: true, tickets: 3,
    summary: "Reviewed the notification PRD, identified 3 implementation tasks, and agreed on priority.",
  },
  {
    id: 3,
    title: "Backend Sync — Auth Middleware",
    date: "Jun 15", time: "11:00 AM", duration: "22 min", participants: 3,
    transcribed: false, tickets: 0, summary: null,
  },
];

export default function MeetingsPage() {
  return (
    <div className="min-h-screen bg-canvas">
      <TopNav />

      <div className="mx-auto max-w-5xl space-y-8 px-5 py-10 md:px-8 md:py-12">
        <header className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <Eyebrow>Meeting Intelligence</Eyebrow>
            <h1 className="mt-2 text-3xl font-semibold tracking-tight text-fg">Meetings</h1>
            <p className="mt-1.5 text-base text-fg-muted">
              Transcribe recordings, extract action items, and draft tickets automatically.
            </p>
          </div>
          <Button>
            <Upload size={15} strokeWidth={2} />
            Upload recording
          </Button>
        </header>

        <div className="space-y-4">
          {MEETINGS.map((m) => (
            <Panel
              key={m.id}
              className="p-5 transition-all hover:border-line-strong hover:shadow-md"
            >
              <div className="flex items-start justify-between gap-6">
                <div className="min-w-0 flex-1">
                  <div className="mb-2 flex flex-wrap items-center gap-2.5">
                    <h3 className="text-base font-semibold text-fg">{m.title}</h3>
                    {m.transcribed ? (
                      <span className="inline-flex items-center gap-1.5 rounded-md bg-ok/10 px-2 py-0.5 text-xs font-medium text-ok">
                        <CheckCircle2 size={12} strokeWidth={2.2} /> Transcribed
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1.5 rounded-md bg-warn/10 px-2 py-0.5 text-xs font-medium text-warn">
                        <Loader2 size={12} strokeWidth={2.2} className="animate-spin" /> Processing
                      </span>
                    )}
                  </div>

                  {m.summary && (
                    <p className="mb-4 max-w-2xl text-sm leading-relaxed text-fg-muted">
                      {m.summary}
                    </p>
                  )}

                  <div className="flex flex-wrap items-center gap-x-5 gap-y-1.5 text-xs text-fg-faint">
                    <span className="inline-flex items-center gap-1.5">
                      <Calendar size={12} strokeWidth={2} />
                      {m.date} · {m.time}
                    </span>
                    <span className="inline-flex items-center gap-1.5">
                      <Clock size={12} strokeWidth={2} />
                      {m.duration}
                    </span>
                    <span className="inline-flex items-center gap-1.5">
                      <Users size={12} strokeWidth={2} />
                      {m.participants} participants
                    </span>
                  </div>
                </div>

                {m.tickets > 0 && (
                  <div className="flex flex-shrink-0 flex-col items-end gap-1">
                    <span className="inline-flex items-center gap-1.5 rounded-lg bg-accent-soft px-3 py-1.5 text-sm font-semibold text-accent-strong">
                      <Ticket size={14} strokeWidth={2} />
                      {m.tickets}
                    </span>
                    <span className="text-xs text-fg-faint">tickets drafted</span>
                  </div>
                )}
              </div>
            </Panel>
          ))}
        </div>
      </div>
    </div>
  );
}
