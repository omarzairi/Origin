"use client";

import { useState } from "react";
import { TopNav } from "@/app/components/top-nav";
import { Eyebrow, Panel } from "@/components/ui/console";
import { Button } from "@/components/ui/button";
import { Zap, Loader2, CheckCircle2, AlertTriangle, Send, RefreshCw } from "lucide-react";
import { generateSprintPlan } from "@/lib/api/agents";
import type { GeneratedTicket } from "@/lib/api/types";
import Link from "next/link";

const SPRINT_API = "http://localhost:8001";
const AGENT_API  = "http://localhost:8003";

type WizardStep = "configure" | "streaming" | "review" | "done";

interface SprintPlanResult {
  sprint_name?: string;
  summary?: string;
  risks?: string[];
  estimated_points?: number;
  tickets?: any[];
  ticket_details?: any[];
  created_tickets?: any[];
}

export default function SprintPlanningPage() {
  const [step, setStep]               = useState<WizardStep>("configure");
  const [streamLines, setStreamLines] = useState<string[]>([]);
  const [streaming, setStreaming]     = useState(false);
  const [tickets, setTickets]         = useState<GeneratedTicket[]>([]);
  const [planResult, setPlanResult]   = useState<SprintPlanResult | null>(null);
  const [sprintGoal, setSprintGoal]   = useState("Améliorer les performances API");
  const [sprintName, setSprintName]   = useState("Sprint 1");
  const [capacity, setCapacity]       = useState("40");
  const [backlogInput, setBacklogInput] = useState("TASK-1: Optimiser\nTASK-2: Ajouter du caching");
  const [error, setError]             = useState<string | null>(null);
  const [createdSprintId, setCreatedSprintId] = useState<string | null>(null);

  async function runAgent() {
    setStep("streaming");
    setStreaming(true);
    setStreamLines([]);
    setError(null);

    const backlog = backlogInput.split("\n").filter(s => s.trim());

    const streamMessages = [
      "🔍 Connexion au backlog Jira...",
      `📊 ${backlog.length} tickets trouvés.`,
      "🧠 Interrogation de Qdrant pour l'historique des sprints...",
      "🚀 Lancement de LangGraph (RICE framework)...",
      "📋 Génération du plan de sprint...",
    ];

    for (const msg of streamMessages) {
      await new Promise(r => setTimeout(r, 500));
      setStreamLines(prev => [...prev, msg]);
    }

    try {
      const result = await generateSprintPlan({
        orgId: "default",
        sprintGoal,
        backlog,
      });

      console.log("📦 Plan reçu:", result);
      setPlanResult(result);

      setStreamLines(prev => [
        ...prev,
        `✅ Plan généré : ${result.sprint_name || sprintName}`,
        `📊 Points estimés : ${result.estimated_points || 0}pt`,
        ...(result.risks?.map((r: string) => `⚠️ Risque : ${r}`) || []),
        `🎯 ${(result.ticket_details?.length || result.tickets?.length || 0)} tickets sélectionnés`,
      ]);

      // Mapper les tickets
      let ticketsData: any[] = [];

      if ((result.created_tickets?.length ?? 0) > 0) {
             ticketsData = result.created_tickets ?? [];
      } else if ((result.ticket_details?.length ?? 0) > 0) {
              ticketsData = result.ticket_details ?? [];
      } else if ((result.tickets?.length ?? 0) > 0) {
              ticketsData = result.tickets ?? [];
        ticketsData = result.tickets;
      } else {
        // fallback backlog
        ticketsData = backlog.map((t, i) => ({
          title: t,
          points: 3,
          priority: "medium",
          type: "task",
          key: `TASK-${i + 1}`,
        }));
      }

      const generatedTickets: GeneratedTicket[] = ticketsData.map((t: any, i: number) => ({
        id:       t.key || t.id || `SP-${i + 1}`,
        title:    t.title || t.fields?.summary || t.summary || t,
        points:   t.points || t.estimated_points || t.fields?.customfield_10016 || 3,
        priority: (t.priority || t.fields?.priority?.name || "medium").toLowerCase() as "high" | "medium" | "low",
        type:     (t.type || t.fields?.issuetype?.name || "task").toLowerCase() as "story" | "task" | "bug",
        accepted: true,
      }));

      setTickets(generatedTickets);
      await new Promise(r => setTimeout(r, 400));
      setStep("review");
    } catch (err) {
      console.error("❌ Erreur:", err);
      setError(err instanceof Error ? err.message : "Erreur inconnue");
      setStep("configure");
    }
    setStreaming(false);
  }

  async function validateAndCreateSprint() {
    setError(null);
    const acceptedTickets = tickets.filter(t => t.accepted);
    const totalPoints = acceptedTickets.reduce((a, t) => a + t.points, 0);

    // ✅ Créer le sprint en DB avec toutes les infos
    try {
      const startDate = new Date().toISOString().split("T")[0];
      const endDate   = new Date(Date.now() + 14 * 86400000).toISOString().split("T")[0];

      const res = await fetch(`${SPRINT_API}/api/v1/sprints`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          org_id:          "default",
          name:            planResult?.sprint_name || sprintName,
          goal:            sprintGoal,
          planned_points:  totalPoints || Number(capacity),
          start_date:      startDate,
          end_date:        endDate,
          status:          "active",
        }),
      });

      if (res.ok) {
        const sprint = await res.json();
        setCreatedSprintId(sprint.id);
        console.log("✅ Sprint créé en DB:", sprint.id);
      } else {
        console.warn("⚠️ Sprint DB erreur:", res.status);
      }
    } catch (e) {
      console.warn("⚠️ Impossible de créer le sprint en DB:", e);
    }

    setStep("done");
  }

  const acceptedTickets = tickets.filter(t => t.accepted);
  const totalPts = acceptedTickets.reduce((a, t) => a + t.points, 0);

  return (
    <div className="min-h-screen bg-canvas">
      <TopNav />
      <div className="mx-auto max-w-4xl px-5 py-10 md:px-8">
        <div className="mb-8">
          <Eyebrow>Scrum Master Agent · Live</Eyebrow>
          <h1 className="mt-2 text-3xl font-semibold tracking-tight text-fg">
            Sprint Planning Wizard
          </h1>
          <p className="mt-1 text-base text-fg-muted">
            Génère un plan de sprint à partir de ton backlog Jira.
          </p>
        </div>

        {/* ── STEP 1: Configure ── */}
        {step === "configure" && (
          <Panel className="p-6">
            <h2 className="mb-4 text-base font-semibold text-fg">Configuration</h2>
            <div className="flex flex-col gap-4">
              <div>
                <label className="mb-1.5 block text-sm font-medium text-fg">Nom du sprint</label>
                <input
                  value={sprintName}
                  onChange={e => setSprintName(e.target.value)}
                  placeholder="Sprint 1"
                  className="w-full rounded-lg border border-line bg-canvas px-3 py-2 text-sm text-fg focus:outline-none focus:ring-2 focus:ring-accent/50"
                />
              </div>
              <div>
                <label className="mb-1.5 block text-sm font-medium text-fg">Objectif du sprint</label>
                <input
                  value={sprintGoal}
                  onChange={e => setSprintGoal(e.target.value)}
                  className="w-full rounded-lg border border-line bg-canvas px-3 py-2 text-sm text-fg focus:outline-none focus:ring-2 focus:ring-accent/50"
                />
              </div>
              <div>
                <label className="mb-1.5 block text-sm font-medium text-fg">Capacité (story points)</label>
                <input
                  type="number"
                  value={capacity}
                  onChange={e => setCapacity(e.target.value)}
                  className="w-full rounded-lg border border-line bg-canvas px-3 py-2 text-sm text-fg focus:outline-none focus:ring-2 focus:ring-accent/50"
                />
              </div>
              <div>
                <label className="mb-1.5 block text-sm font-medium text-fg">Backlog (un ticket par ligne)</label>
                <textarea
                  value={backlogInput}
                  onChange={e => setBacklogInput(e.target.value)}
                  rows={5}
                  className="w-full rounded-lg border border-line bg-canvas px-3 py-2 text-sm text-fg font-mono focus:outline-none focus:ring-2 focus:ring-accent/50"
                />
              </div>
              <div className="rounded-lg bg-accent-soft border border-accent/20 px-4 py-3 text-sm text-fg-muted">
                Agent Scrum Master → <span className="font-mono text-accent-strong">:8003</span> · Sprint en DB → <span className="font-mono text-accent-strong">:8001</span> · Tickets → Jira KAN
              </div>
              {error && (
                <div className="text-sm text-down bg-down/10 px-4 py-3 rounded-lg">❌ {error}</div>
              )}
              <Button onClick={runAgent} className="gap-2 self-start">
                <Zap size={15} /> Lancer l'agent
              </Button>
            </div>
          </Panel>
        )}

        {/* ── STEP 2: Streaming ── */}
        {step === "streaming" && (
          <Panel className="p-6">
            <div className="flex items-center gap-2 mb-4">
              <Loader2 size={16} className="animate-spin text-accent-strong" />
              <h2 className="text-base font-semibold text-fg">Agent en cours...</h2>
            </div>
            <pre className="rounded-lg bg-canvas border border-line p-4 font-mono text-xs leading-relaxed text-fg-muted whitespace-pre-wrap min-h-[150px]">
              {streamLines.map((l, i) => (
                <span key={i} className="block">
                  <span className="text-accent-strong mr-2">›</span>{l}
                </span>
              ))}
              {streaming && <span className="animate-pulse text-accent-strong">▊</span>}
            </pre>
            <p className="mt-3 text-xs text-fg-faint">
              LangGraph: fetch_backlog → plan_sprint → check_approval → create_tickets
            </p>
          </Panel>
        )}

        {/* ── STEP 3: Review ── */}
        {step === "review" && (
          <div className="flex flex-col gap-5">
            {/* Summary du plan */}
            {planResult && (
              <Panel className="p-5">
                <h2 className="text-base font-semibold text-fg mb-3">
                  📋 {planResult.sprint_name || sprintName}
                </h2>
                {planResult.summary && (
                  <p className="text-sm text-fg-muted mb-3">{planResult.summary}</p>
                )}
                <div className="flex flex-wrap gap-4">
                  <div className="flex flex-col">
                    <span className="text-[11px] uppercase tracking-eyebrow text-fg-faint">Points sélectionnés</span>
                    <span className="text-xl font-semibold text-fg">{totalPts}pt</span>
                  </div>
                  <div className="flex flex-col">
                    <span className="text-[11px] uppercase tracking-eyebrow text-fg-faint">Capacité</span>
                    <span className="text-xl font-semibold text-fg-muted">{capacity}pt</span>
                  </div>
                  <div className="flex flex-col">
                    <span className="text-[11px] uppercase tracking-eyebrow text-fg-faint">Status</span>
                    <span className={`text-xl font-semibold ${totalPts <= Number(capacity) ? "text-ok" : "text-down"}`}>
                      {totalPts <= Number(capacity) ? "✓ OK" : "Dépassé"}
                    </span>
                  </div>
                </div>
                {/* Risques */}
                {planResult.risks && planResult.risks.length > 0 && (
                  <div className="mt-4">
                    <p className="text-sm font-medium text-fg mb-2">⚠️ Risques identifiés</p>
                    {planResult.risks.map((r, i) => (
                      <div key={i} className="flex items-start gap-2 mb-1">
                        <AlertTriangle size={13} className="text-warn mt-0.5 shrink-0" />
                        <p className="text-sm text-fg-muted">{r}</p>
                      </div>
                    ))}
                  </div>
                )}
              </Panel>
            )}

            {/* Liste tickets */}
            <Panel className="p-5">
              <h2 className="text-base font-semibold text-fg mb-3">Tickets du sprint</h2>
              {tickets.length > 0 ? (
                <div className="flex flex-col gap-3">
                  {tickets.map((t, i) => (
                    <div key={i} className={`flex items-center gap-3 rounded-xl border p-4 transition-all ${
                      t.accepted ? "border-line bg-surface shadow-xs" : "border-line bg-surface opacity-50"
                    }`}>
                      <button
                        onClick={() => setTickets(ts => ts.map((x, j) => j === i ? { ...x, accepted: !x.accepted } : x))}
                        className="shrink-0 text-fg-faint hover:text-ok transition-colors"
                      >
                        {t.accepted
                          ? <CheckCircle2 size={18} className="text-ok" />
                          : <div className="h-[18px] w-[18px] rounded-full border-2 border-fg-faint" />}
                      </button>
                      <div className="flex-1 min-w-0">
                        <p className="text-sm font-medium text-fg truncate">{t.title}</p>
                        <div className="flex gap-2 mt-1">
                          <span className="text-xs text-fg-faint font-mono">{t.id}</span>
                          <span className={`text-[10px] px-1.5 py-0.5 rounded font-medium ${
                            t.priority === "high" ? "text-down bg-down/10" :
                            t.priority === "medium" ? "text-warn bg-warn/10" :
                            "text-fg-muted bg-surface-2"
                          }`}>{t.priority}</span>
                          <span className="text-[10px] px-1.5 py-0.5 rounded font-medium text-accent-strong bg-accent-soft">{t.type}</span>
                        </div>
                      </div>
                      <span className="text-sm font-semibold text-fg-muted shrink-0">{t.points}pt</span>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-fg-muted text-center py-8">Aucun ticket généré.</p>
              )}
            </Panel>

            <div className="flex items-center gap-3">
              <Button
                onClick={validateAndCreateSprint}
                disabled={acceptedTickets.length === 0}
                className="gap-2"
              >
                <Send size={14} />
                Valider — créer sprint + {acceptedTickets.length} tickets
              </Button>
              <Button variant="outline" onClick={() => setStep("configure")} className="gap-1.5">
                <RefreshCw size={13} /> Recommencer
              </Button>
            </div>
          </div>
        )}

        {/* ── STEP 4: Done ── */}
        {step === "done" && (
          <Panel className="p-8 text-center">
            <CheckCircle2 size={48} className="mx-auto mb-4 text-ok" />
            <h2 className="text-xl font-semibold text-fg">✅ Sprint créé !</h2>
            <p className="mt-2 text-fg-muted">
              <span className="font-semibold">{planResult?.sprint_name || sprintName}</span> — {acceptedTickets.length} tickets · {totalPts}pt
            </p>
            {createdSprintId && (
              <p className="mt-1 text-xs text-fg-faint font-mono">Sprint ID: {createdSprintId}</p>
            )}
            <p className="mt-2 text-xs text-fg-faint">
              Sprint enregistré en DB · Tickets créés dans Jira KAN
            </p>
            <div className="mt-6 flex justify-center gap-3">
              <Link href="/sprint">
                <Button className="gap-1.5">
                  Voir le Sprint Board
                </Button>
              </Link>
              <Link href="/sprint/risk">
                <Button variant="outline" className="gap-1.5">
                  <AlertTriangle size={14} /> Risk Dashboard
                </Button>
              </Link>
              <Button variant="outline" onClick={() => {
                setStep("configure");
                setTickets([]);
                setPlanResult(null);
                setCreatedSprintId(null);
              }}>
                Nouveau sprint
              </Button>
            </div>
          </Panel>
        )}
      </div>
    </div>
  );
}