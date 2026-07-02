"use client";

import { useState, useEffect } from "react";
import Link from "next/link";
import {
  ArrowRight,
  LayoutDashboard,
  AlertTriangle,
  Zap,
  CheckCircle2,
  Circle,
  Loader2,
  RefreshCw,
  ChevronRight,
} from "lucide-react";
import { Eyebrow } from "@/components/ui/console";
import { Button } from "@/components/ui/button";

const SPRINT_API =
  process.env.NEXT_PUBLIC_SPRINT_API_URL ??
  "http://localhost:8001";

type Status = "todo" | "in_progress" | "review" | "done";

interface Ticket {
  id: string;
  key: string;
  title: string;
  priority: "high" | "medium" | "low";
  assignee: string;
  points: number;
  status: Status;
  blocker?: boolean;
}

interface SprintInfo {
  name: string;
  planned_points: number;
  completed_points: number;
  start_date?: string;
  end_date?: string;
}

const COLUMNS: { id: Status; label: string; accent: string }[] = [
  { id: "todo",        label: "To Do",      accent: "bg-fg-faint/20" },
  { id: "in_progress", label: "In Progress", accent: "bg-warn/10" },
  { id: "review",      label: "In Review",   accent: "bg-accent-soft" },
  { id: "done",        label: "Done",        accent: "bg-ok/10" },
];

const PRIORITY_COLOR: Record<string, string> = {
  high:   "text-down bg-down/10",
  medium: "text-warn bg-warn/10",
  low:    "text-fg-muted bg-surface-2",
};

const STATUS_MAP: Record<string, Status> = {
  "À faire":    "todo",
  "A faire":    "todo",
  "To Do":      "todo",
  "En cours":   "in_progress",
  "In Progress":"in_progress",
  "En revue":   "review",
  "In Review":  "review",
  "Terminé":    "done",
  "Terminé(e)": "done",
  "Done":       "done",
};

const STATUS_ICON: Record<Status, React.ReactNode> = {
  todo:        <Circle size={13} className="text-fg-faint" />,
  in_progress: <Loader2 size={13} className="text-warn animate-spin" />,
  review:      <RefreshCw size={13} className="text-accent" />,
  done:        <CheckCircle2 size={13} className="text-ok" />,
};

function TicketCard({ ticket }: { ticket: Ticket }) {
  return (
    <div className="flex flex-col gap-3 rounded-xl border border-line bg-surface p-4 shadow-xs transition-all hover:border-line-strong hover:shadow-sm">
      <p className="text-sm font-medium leading-snug text-fg">{ticket.title}</p>
      <div className="flex items-center justify-between">
        <span className={`rounded-md px-2 py-0.5 text-[11px] font-medium ${PRIORITY_COLOR[ticket.priority] ?? PRIORITY_COLOR.medium}`}>
          {ticket.priority}
        </span>
        <div className="flex items-center gap-2">
          <span className="flex h-6 w-6 items-center justify-center rounded-full bg-accent-soft text-[10px] font-semibold text-accent-strong">
            {ticket.assignee}
          </span>
          <span className="text-xs text-fg-faint">{ticket.points}pt</span>
        </div>
      </div>
      <div className="flex items-center gap-1.5 text-[11px] text-fg-faint">
        {STATUS_ICON[ticket.status]}
        <span className="font-mono">{ticket.key}</span>
      </div>
    </div>
  );
}

export default function SprintBoardPage() {
  const [tickets, setTickets]   = useState<Ticket[]>([]);
  const [sprint, setSprint]     = useState<SprintInfo | null>(null);
  const [loading, setLoading]   = useState(true);
  const [error, setError]       = useState<string | null>(null);

  useEffect(() => {
    async function load() {
      setLoading(true);
      setError(null);

      // 1. Tickets Jira
      try {
        const res  = await fetch(`${SPRINT_API}/api/v1/mcp/jira/get_board`);
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();
        const issues: any[] = (data.projects ?? []).flatMap((p: any) => p.issues ?? []);

        const mapped: Ticket[] = issues.map((issue: any) => {
          // Récupérer le statut
          const statusName = issue.fields?.status?.name ?? "À faire";
          // Utiliser le mapping français/anglais
          const status = STATUS_MAP[statusName] || "todo";
          
          // Récupérer la priorité
          const priorityRaw: string = (issue.fields?.priority?.name ?? "medium").toLowerCase();
          const priority = (["high","medium","low"].includes(priorityRaw) ? priorityRaw : "medium") as Ticket["priority"];
          
          // Récupérer l'assignee
          const assignee = issue.fields?.assignee?.displayName ?? issue.fields?.assignee?.name ?? "N/A";
          const assigneeShort = assignee !== "N/A" ? assignee.substring(0, 2).toUpperCase() : "?";
          
          return {
            id:       issue.id,
            key:      issue.key,
            title:    issue.fields?.summary ?? "Sans titre",
            priority,
            assignee: assigneeShort,
            points:   issue.fields?.customfield_10016 ?? 3,
            status,
          };
        });
        setTickets(mapped);
      } catch (e) {
        console.error("Erreur chargement tickets:", e);
        setError("Impossible de charger les tickets Jira");
      }

      // 2. Sprint actif (optionnel)
      try {
        const res = await fetch(`${SPRINT_API}/api/v1/mcp/sprints/get_active_sprint?org_id=default`);
        if (res.ok) {
          const data = await res.json();
          setSprint({
            name: data.name || "Sprint actif",
            planned_points: data.planned_points || 0,
            completed_points: data.completed_points || 0,
            start_date: data.start_date,
            end_date: data.end_date,
          });
        }
      } catch {
        // pas de sprint actif, on ignore
      }

      setLoading(false);
    }
    load();
  }, []);

  const byStatus = (s: Status) => tickets.filter(t => t.status === s);
  const pct = sprint && sprint.planned_points > 0
    ? Math.round((sprint.completed_points / sprint.planned_points) * 100)
    : 0;

  if (loading) {
    return (
      <div className="min-h-screen bg-canvas flex items-center justify-center">
        <Loader2 size={40} className="animate-spin text-accent-strong" />
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-canvas">
      {/* Header */}
      <header className="border-b border-line bg-surface/80 backdrop-blur-sm">
        <div className="mx-auto flex max-w-screen-xl items-center justify-between px-5 py-4 md:px-8">
          <div className="flex items-center gap-2 text-sm text-fg-muted">
            <Link href="/" className="hover:text-fg">Origin</Link>
            <ChevronRight size={14} />
            <span className="text-fg">Sprint Board</span>
          </div>
          <div className="flex items-center gap-3">
            <Link href="/sprint/risk">
              <Button variant="outline" size="sm" className="gap-1.5">
                <AlertTriangle size={14} /> Risk Dashboard
              </Button>
            </Link>
            <Link href="/sprint/planning">
              <Button size="sm" className="gap-1.5">
                <Zap size={14} /> Plan Sprint
              </Button>
            </Link>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-screen-xl px-5 py-10 md:px-8">
        {/* Title */}
        <div className="mb-8">
          <Eyebrow>
            {sprint ? `${sprint.name} · Jira KAN` : "Sprint Board · Jira KAN"}
          </Eyebrow>
          <h1 className="mt-2 text-3xl font-semibold tracking-tight text-fg">Sprint Board</h1>
          {error && (
            <p className="mt-1 text-sm text-down">{error}</p>
          )}
          {!error && tickets.length === 0 && (
            <p className="mt-1 text-sm text-fg-muted">Aucun ticket trouvé dans Jira</p>
          )}
        </div>

        {/* Meta strip */}
        <div className="mb-8 rounded-xl border border-line bg-surface p-5 shadow-xs">
          <div className="flex flex-wrap items-center gap-6">
            <div className="flex flex-col">
              <span className="text-[11px] uppercase tracking-eyebrow text-fg-faint">Total tickets</span>
              <span className="text-lg font-semibold text-fg">{tickets.length}</span>
            </div>
            <div className="flex flex-col">
              <span className="text-[11px] uppercase tracking-eyebrow text-fg-faint">Done</span>
              <span className="text-lg font-semibold text-ok">{byStatus("done").length}</span>
            </div>
            <div className="flex flex-col">
              <span className="text-[11px] uppercase tracking-eyebrow text-fg-faint">In Progress</span>
              <span className="text-lg font-semibold text-warn">{byStatus("in_progress").length}</span>
            </div>
            {sprint && (
              <>
                <div className="flex flex-col">
                  <span className="text-[11px] uppercase tracking-eyebrow text-fg-faint">Points</span>
                  <span className="text-lg font-semibold text-fg">{sprint.completed_points}/{sprint.planned_points}</span>
                </div>
                <div className="ml-auto hidden w-48 sm:block">
                  <div className="mb-1 flex justify-between text-[11px] text-fg-faint">
                    <span>Progress</span><span>{pct}%</span>
                  </div>
                  <div className="h-1.5 w-full overflow-hidden rounded-full bg-surface-2">
                    <div className="h-full rounded-full bg-accent transition-all" style={{ width: `${pct}%` }} />
                  </div>
                </div>
              </>
            )}
          </div>
        </div>

        {/* Kanban */}
        <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 xl:grid-cols-4">
          {COLUMNS.map(col => (
            <div key={col.id} className="flex flex-col gap-3">
              <div className={`flex items-center justify-between rounded-lg px-3 py-2 ${col.accent}`}>
                <div className="flex items-center gap-2">
                  {STATUS_ICON[col.id]}
                  <span className="text-sm font-medium text-fg">{col.label}</span>
                </div>
                <span className="rounded-md bg-surface px-1.5 py-0.5 text-xs font-medium text-fg-muted">
                  {byStatus(col.id).length}
                </span>
              </div>
              <div className="flex flex-col gap-3">
                {byStatus(col.id).map(t => <TicketCard key={t.id} ticket={t} />)}
                {byStatus(col.id).length === 0 && (
                  <div className="rounded-xl border border-dashed border-line p-6 text-center text-sm text-fg-faint">
                    No tickets
                  </div>
                )}
              </div>
            </div>
          ))}
        </div>

        {/* Quick links */}
        <div className="mt-10 grid gap-4 sm:grid-cols-2">
          {[
            { href: "/sprint/risk",     icon: AlertTriangle,   label: "Risk Dashboard",     desc: "Burn-down analysis and sprint health score" },
            { href: "/sprint/planning", icon: LayoutDashboard, label: "AI Planning Wizard",  desc: "Let the Scrum Master Agent plan your next sprint" },
          ].map(({ href, icon: Icon, label, desc }) => (
            <Link key={href} href={href}
              className="group flex items-center gap-4 rounded-xl border border-line bg-surface p-5 shadow-xs transition-all hover:border-line-strong hover:shadow-sm">
              <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-surface-2 text-fg-muted transition-colors group-hover:bg-accent-soft group-hover:text-accent-strong">
                <Icon size={18} strokeWidth={1.8} />
              </span>
              <div className="flex-1">
                <p className="text-sm font-semibold text-fg">{label}</p>
                <p className="text-sm text-fg-muted">{desc}</p>
              </div>
              <ArrowRight size={15} className="shrink-0 text-fg-faint transition-transform group-hover:translate-x-0.5 group-hover:text-accent-strong" />
            </Link>
          ))}
        </div>
      </main>
    </div>
  );
}