
"use client";

import { useState } from "react";
import { TopNav } from "@/app/components/top-nav";
import { Eyebrow, Panel } from "@/components/ui/console";
import { Button } from "@/components/ui/button";
import {
  Zap,
  Loader2,
  CheckCircle2,
  AlertTriangle,
  Send,
  RefreshCw,
} from "lucide-react";
import { generateSprintPlan } from "@/lib/api/agents";
import type { GeneratedTicket } from "@/lib/api/types";
import Link from "next/link";

const SPRINT_API = "http://localhost:8001";

type WizardStep = "configure" | "streaming" | "review" | "done";

interface SprintTicket {
  id?: string;
  key?: string;
  title?: string;
  summary?: string;
  points?: number;
  story_points?: number;
  estimated_points?: number;
  priority?: string;
  type?: string;

  fields?: {
    summary?: string;

    priority?: {
      name?: string;
    };

    issuetype?: {
      name?: string;
    };

    customfield_10016?: number | null;
    story_points?: number | null;
  };
}

interface SprintPlanResult {
  sprint_name?: string;
  sprint_goal?: string;
  goal?: string;

  capacity?: number;

  summary?: string;

  risks?: string[];

  estimated_points?: number;
  total_points?: number;

  tickets?: SprintTicket[];
  ticket_details?: SprintTicket[];
  created_tickets?: SprintTicket[];
}

export default function SprintPlanningPage() {
  // =========================================================
  // STATE
  // =========================================================

  const [step, setStep] =
    useState<WizardStep>("configure");

  const [streamLines, setStreamLines] =
    useState<string[]>([]);

  const [streaming, setStreaming] =
    useState(false);

  const [tickets, setTickets] =
    useState<GeneratedTicket[]>([]);

  const [planResult, setPlanResult] =
    useState<SprintPlanResult | null>(null);

  const [sprintGoal, setSprintGoal] = useState(
    "Améliorer les performances API"
  );

  const [sprintName, setSprintName] =
    useState("Sprint 1");

  const [capacity, setCapacity] =
    useState("40");

  const [backlogInput, setBacklogInput] =
    useState(
      "TASK-1: Optimiser\nTASK-2: Ajouter du caching"
    );

  const [error, setError] =
    useState<string | null>(null);

  /*
   * IMPORTANT
   *
   * Cet ID est créé dynamiquement par :
   *
   * POST /api/v1/sprints
   *
   * Il n'est jamais hardcodé.
   */
  const [createdSprintId, setCreatedSprintId] =
    useState<string | null>(null);

  // =========================================================
  // GET TICKET POINTS
  // =========================================================

  function getTicketPoints(
    ticket: SprintTicket
  ): number {
    const possibleValues = [
      ticket.points,
      ticket.story_points,
      ticket.estimated_points,
      ticket.fields?.customfield_10016,
      ticket.fields?.story_points,
    ];

    for (const value of possibleValues) {
      if (
        typeof value === "number" &&
        Number.isFinite(value)
      ) {
        return value;
      }
    }

    return 0;
  }

  // =========================================================
  // MAP BACKEND TICKET -> FRONTEND TICKET
  // =========================================================

  function mapTicket(
    ticket: SprintTicket,
    index: number
  ): GeneratedTicket {
    const title =
      ticket.title ||
      ticket.summary ||
      ticket.fields?.summary ||
      `Ticket ${index + 1}`;

    const points =
      getTicketPoints(ticket);

    const priority = (
      ticket.priority ||
      ticket.fields?.priority?.name ||
      "medium"
    ).toLowerCase() as
      | "high"
      | "medium"
      | "low";

    const type = (
      ticket.type ||
      ticket.fields?.issuetype?.name ||
      "task"
    ).toLowerCase() as
      | "story"
      | "task"
      | "bug";

    return {
      id:
        ticket.key ||
        ticket.id ||
        `SP-${index + 1}`,

      title,

      points,

      priority,

      type,

      accepted: true,
    };
  }

  // =========================================================
  // CREATE SPRINT
  // =========================================================

  async function createSprint(): Promise<string> {
    const plannedPoints =
      Number(capacity);

    if (
      !Number.isFinite(plannedPoints) ||
      plannedPoints <= 0
    ) {
      throw new Error(
        "La capacité du sprint doit être supérieure à 0."
      );
    }

    if (!sprintName.trim()) {
      throw new Error(
        "Le nom du sprint est obligatoire."
      );
    }

    if (!sprintGoal.trim()) {
      throw new Error(
        "L'objectif du sprint est obligatoire."
      );
    }

    const startDate =
      new Date();

    const endDate =
      new Date(
        startDate.getTime() +
          14 *
            24 *
            60 *
            60 *
            1000
      );

    const formatDate = (
      date: Date
    ) =>
      date
        .toISOString()
        .split("T")[0];

    setStreamLines((prev) => [
      ...prev,
      "📝 Création du sprint en DB...",
    ]);

    const response =
      await fetch(
        `${SPRINT_API}/api/v1/sprints`,
        {
          method: "POST",

          headers: {
            "Content-Type":
              "application/json",
          },

          body: JSON.stringify({
            org_id: "default",

            name: sprintName.trim(),

            goal: sprintGoal.trim(),

            planned_points:
              plannedPoints,

            start_date:
              formatDate(
                startDate
              ),

            end_date:
              formatDate(
                endDate
              ),

            status: "active",
          }),
        }
      );

    if (!response.ok) {
      const errorText =
        await response.text();

      throw new Error(
        `Erreur création sprint DB ${response.status}: ${
          errorText ||
          "Erreur inconnue"
        }`
      );
    }

    const sprint =
      await response.json();

    console.log(
      "✅ Sprint créé en DB:",
      sprint
    );

    const sprintId =
      sprint?.id?.toString();

    if (!sprintId) {
      throw new Error(
        "Le backend n'a pas retourné l'identifiant du sprint."
      );
    }

    /*
     * IMPORTANT :
     *
     * On garde le vrai ID PostgreSQL.
     */
    setCreatedSprintId(
      sprintId
    );

    setStreamLines((prev) => [
      ...prev,
      `✅ Sprint créé : ${
        sprint.name ||
        sprintName
      }`,
      `🆔 Sprint ID : ${sprintId}`,
    ]);

    return sprintId;
  }

  // =========================================================
  // RUN SCRUM MASTER
  // =========================================================

  async function runAgent() {
    setStep("streaming");
    setStreaming(true);
    setStreamLines([]);
    setError(null);

    try {
      // =====================================================
      // 1. BACKLOG
      // =====================================================

      const backlog =
        backlogInput
          .split("\n")
          .map((item) =>
            item.trim()
          )
          .filter(Boolean);

      if (
        backlog.length === 0
      ) {
        throw new Error(
          "Le backlog est vide."
        );
      }

      // =====================================================
      // 2. CREATE SPRINT FIRST
      // =====================================================

      const sprintId =
        await createSprint();

      // =====================================================
      // 3. SCRUM MASTER
      // =====================================================

      const streamMessages = [
        "🔍 Connexion au backlog Jira...",
        `📊 ${backlog.length} tickets trouvés.`,
        "🧠 Interrogation de Qdrant pour l'historique des sprints...",
        "🚀 Lancement de LangGraph (RICE framework)...",
        `🔗 Association au sprint ${sprintId}...`,
        "📋 Génération du plan de sprint...",
      ];

      for (
        const message of
          streamMessages
      ) {
        await new Promise(
          (resolve) =>
            setTimeout(
              resolve,
              400
            )
        );

        setStreamLines(
          (prev) => [
            ...prev,
            message,
          ]
        );
      }

      // =====================================================
      // 4. SEND sprint_id TO BACKEND
      // =====================================================

      const result =
        (await generateSprintPlan(
          {
            orgId:
              "default",

            /*
             * VRAI sprint ID
             *
             * Aucun UUID hardcodé.
             */
            sprintId,

            sprintGoal:
              sprintGoal.trim(),

            backlog,
          }
        )) as SprintPlanResult;

      console.log(
        "📦 Plan reçu:",
        result
      );

      setPlanResult(
        result
      );

      // =====================================================
      // 5. GET TICKETS
      // =====================================================

      let ticketsData:
        SprintTicket[] = [];

      /*
       * Priorité :
       *
       * 1. created_tickets
       * 2. ticket_details
       * 3. tickets
       */

      if (
        Array.isArray(
          result.created_tickets
        ) &&
        result.created_tickets
          .length > 0
      ) {
        ticketsData =
          result.created_tickets;
      } else if (
        Array.isArray(
          result.ticket_details
        ) &&
        result.ticket_details
          .length > 0
      ) {
        ticketsData =
          result.ticket_details;
      } else if (
        Array.isArray(
          result.tickets
        ) &&
        result.tickets.length >
          0
      ) {
        ticketsData =
          result.tickets;
      }

      console.log(
        "🎫 Tickets retournés:",
        ticketsData
      );

      // =====================================================
      // 6. MAP TICKETS
      // =====================================================

      const generatedTickets =
        ticketsData.map(
          (
            ticket,
            index
          ) =>
            mapTicket(
              ticket,
              index
            )
        );

      console.log(
        "🎯 Tickets mappés:",
        generatedTickets
      );

      setTickets(
        generatedTickets
      );

      // =====================================================
      // 7. CALCUL REAL POINTS
      // =====================================================

      const calculatedPoints =
        generatedTickets.reduce(
          (
            total,
            ticket
          ) =>
            total +
            Number(
              ticket.points ||
                0
            ),
          0
        );

      // =====================================================
      // 8. STREAM RESULT
      // =====================================================

      setStreamLines(
        (prev) => [
          ...prev,

          `✅ Plan généré : ${
            result.sprint_name ||
            sprintName
          }`,

          `🎯 ${generatedTickets.length} tickets sélectionnés`,

          `📊 Points réels : ${calculatedPoints} pt`,

          `🔗 Tickets associés au sprint ${sprintId}`,

          ...(result.risks?.map(
            (risk) =>
              `⚠️ Risque : ${risk}`
          ) || []),
        ]
      );

      await new Promise(
        (resolve) =>
          setTimeout(
            resolve,
            400
          )
      );

      setStep(
        "review"
      );
    } catch (err) {
      console.error(
        "❌ Erreur:",
        err
      );

      setError(
        err instanceof Error
          ? err.message
          : "Erreur inconnue"
      );

      setStep(
        "configure"
      );
    } finally {
      setStreaming(
        false
      );
    }
  }

  // =========================================================
  // VALIDATE
  //
  // IMPORTANT :
  // Le sprint existe déjà.
  //
  // Cette fonction NE crée PAS un deuxième sprint.
  // =========================================================

  async function validateAndCreateSprint() {
    setError(null);

    if (
      !createdSprintId
    ) {
      setError(
        "Aucun sprint n'a été créé."
      );

      return;
    }

    const acceptedTickets =
      tickets.filter(
        (ticket) =>
          ticket.accepted
      );

    if (
      acceptedTickets.length ===
      0
    ) {
      setError(
        "Sélectionne au moins un ticket."
      );

      return;
    }

    try {
      const totalPoints =
        acceptedTickets.reduce(
          (
            total,
            ticket
          ) =>
            total +
            Number(
              ticket.points ||
                0
            ),
          0
        );

      console.log(
        "✅ Sprint validé:",
        {
          sprintId:
            createdSprintId,

          tickets:
            acceptedTickets,

          totalPoints,
        }
      );

      setStreamLines(
        (prev) => [
          ...prev,
          "✅ Sprint validé",
          `🆔 Sprint ID : ${createdSprintId}`,
          `🎫 ${acceptedTickets.length} tickets`,
          `📊 ${totalPoints} points`,
        ]
      );

      setStep("done");
    } catch (e) {
      console.error(
        "❌ Erreur validation:",
        e
      );

      setError(
        e instanceof Error
          ? e.message
          : "Impossible de valider le sprint"
      );
    }
  }

  // =========================================================
  // DERIVED VALUES
  // =========================================================

  const acceptedTickets =
    tickets.filter(
      (ticket) =>
        ticket.accepted
    );

  const totalPts =
    acceptedTickets.reduce(
      (
        total,
        ticket
      ) =>
        total +
        Number(
          ticket.points || 0
        ),
      0
    );

  const realSprintName =
    planResult?.sprint_name ||
    sprintName;

  const realSprintGoal =
    planResult?.sprint_goal ||
    planResult?.goal ||
    sprintGoal;

  const realCapacity =
    planResult?.capacity ??
    Number(capacity);

  // =========================================================
  // RENDER
  // =========================================================

  return (
    <div className="min-h-screen bg-canvas">
      <TopNav />

      <div className="mx-auto max-w-4xl px-5 py-10 md:px-8">

        {/* HEADER */}

        <div className="mb-8">
          <Eyebrow>
            Scrum Master Agent · Live
          </Eyebrow>

          <h1 className="mt-2 text-3xl font-semibold tracking-tight text-fg">
            Sprint Planning Wizard
          </h1>

          <p className="mt-1 text-base text-fg-muted">
            Génère un plan de sprint à partir de ton backlog Jira.
          </p>
        </div>

        {/* ===================================================== */}
        {/* STEP 1 — CONFIGURATION */}
        {/* ===================================================== */}

        {step ===
          "configure" && (
          <Panel className="p-6">

            <h2 className="mb-4 text-base font-semibold text-fg">
              Configuration
            </h2>

            <div className="flex flex-col gap-4">

              {/* Sprint name */}

              <div>
                <label className="mb-1.5 block text-sm font-medium text-fg">
                  Nom du sprint
                </label>

                <input
                  value={
                    sprintName
                  }
                  onChange={(
                    event
                  ) =>
                    setSprintName(
                      event.target
                        .value
                    )
                  }
                  placeholder="Sprint 1"
                  className="w-full rounded-lg border border-line bg-canvas px-3 py-2 text-sm text-fg focus:outline-none focus:ring-2 focus:ring-accent/50"
                />
              </div>

              {/* Goal */}

              <div>
                <label className="mb-1.5 block text-sm font-medium text-fg">
                  Objectif du sprint
                </label>

                <input
                  value={
                    sprintGoal
                  }
                  onChange={(
                    event
                  ) =>
                    setSprintGoal(
                      event.target
                        .value
                    )
                  }
                  className="w-full rounded-lg border border-line bg-canvas px-3 py-2 text-sm text-fg focus:outline-none focus:ring-2 focus:ring-accent/50"
                />
              </div>

              {/* Capacity */}

              <div>
                <label className="mb-1.5 block text-sm font-medium text-fg">
                  Capacité (story points)
                </label>

                <input
                  type="number"
                  min="1"
                  value={
                    capacity
                  }
                  onChange={(
                    event
                  ) =>
                    setCapacity(
                      event.target
                        .value
                    )
                  }
                  className="w-full rounded-lg border border-line bg-canvas px-3 py-2 text-sm text-fg focus:outline-none focus:ring-2 focus:ring-accent/50"
                />
              </div>

              {/* Backlog */}

              <div>
                <label className="mb-1.5 block text-sm font-medium text-fg">
                  Backlog (un ticket par ligne)
                </label>

                <textarea
                  value={
                    backlogInput
                  }
                  onChange={(
                    event
                  ) =>
                    setBacklogInput(
                      event.target
                        .value
                    )
                  }
                  rows={5}
                  className="w-full rounded-lg border border-line bg-canvas px-3 py-2 text-sm text-fg font-mono focus:outline-none focus:ring-2 focus:ring-accent/50"
                />
              </div>

              {/* Architecture */}

              <div className="rounded-lg bg-accent-soft border border-accent/20 px-4 py-3 text-sm text-fg-muted">
                Agent Scrum Master →{" "}
                <span className="font-mono text-accent-strong">
                  :8003
                </span>{" "}
                · Sprint DB →{" "}
                <span className="font-mono text-accent-strong">
                  :8001
                </span>{" "}
                · Tickets → Jira KAN
              </div>

              {/* Error */}

              {error && (
                <div className="text-sm text-down bg-down/10 px-4 py-3 rounded-lg">
                  ❌ {error}
                </div>
              )}

              {/* Button */}

              <Button
                onClick={
                  runAgent
                }
                disabled={
                  streaming
                }
                className="gap-2 self-start"
              >
                {streaming ? (
                  <Loader2
                    size={15}
                    className="animate-spin"
                  />
                ) : (
                  <Zap
                    size={15}
                  />
                )}

                {streaming
                  ? "Agent en cours..."
                  : "Lancer l'agent"}
              </Button>
            </div>
          </Panel>
        )}

        {/* ===================================================== */}
        {/* STEP 2 — STREAMING */}
        {/* ===================================================== */}

        {step ===
          "streaming" && (
          <Panel className="p-6">

            <div className="flex items-center gap-2 mb-4">

              <Loader2
                size={16}
                className="animate-spin text-accent-strong"
              />

              <h2 className="text-base font-semibold text-fg">
                Agent en cours...
              </h2>

            </div>

            <pre className="rounded-lg bg-canvas border border-line p-4 font-mono text-xs leading-relaxed text-fg-muted whitespace-pre-wrap min-h-[150px]">
              {streamLines.map(
                (
                  line,
                  index
                ) => (
                  <span
                    key={index}
                    className="block"
                  >
                    <span className="text-accent-strong mr-2">
                      ›
                    </span>

                    {line}
                  </span>
                )
              )}

              {streaming && (
                <span className="animate-pulse text-accent-strong">
                  ▊
                </span>
              )}
            </pre>

            <p className="mt-3 text-xs text-fg-faint">
              Create Sprint → fetch_backlog → plan_sprint → check_approval → create_tickets → link_sprint
            </p>
          </Panel>
        )}

        {/* ===================================================== */}
        {/* STEP 3 — REVIEW */}
        {/* ===================================================== */}

        {step ===
          "review" && (
          <div className="flex flex-col gap-5">

            {/* Sprint information */}

            {planResult && (
              <Panel className="p-5">

                <div className="flex items-center justify-between mb-5">

                  <div>

                    <p className="text-[11px] uppercase tracking-eyebrow text-fg-faint">
                      Sprint généré
                    </p>

                    <h2 className="mt-1 text-xl font-semibold text-fg">
                      {
                        realSprintName
                      }
                    </h2>

                    {createdSprintId && (
                      <p className="mt-1 text-[10px] font-mono text-fg-faint">
                        ID:{" "}
                        {
                          createdSprintId
                        }
                      </p>
                    )}

                  </div>

                  <span className="rounded-full bg-accent-soft px-3 py-1 text-xs font-medium text-accent-strong">
                    {
                      acceptedTickets.length
                    }{" "}
                    tickets
                  </span>

                </div>

                {/* Goal */}

                <div className="mb-5 rounded-lg border border-line bg-surface p-4">

                  <p className="text-[11px] uppercase tracking-eyebrow text-fg-faint">
                    Objectif du sprint
                  </p>

                  <p className="mt-1 text-sm text-fg">
                    {
                      realSprintGoal
                    }
                  </p>

                </div>

                {/* Metrics */}

                <div className="grid grid-cols-2 md:grid-cols-4 gap-3">

                  {/* Capacity */}

                  <div className="rounded-lg border border-line bg-surface p-4">

                    <span className="text-[11px] uppercase tracking-eyebrow text-fg-faint">
                      Capacité
                    </span>

                    <p className="mt-1 text-xl font-semibold text-fg">
                      {
                        realCapacity
                      }{" "}
                      pt
                    </p>

                  </div>

                  {/* Points */}

                  <div className="rounded-lg border border-line bg-surface p-4">

                    <span className="text-[11px] uppercase tracking-eyebrow text-fg-faint">
                      Points sélectionnés
                    </span>

                    <p className="mt-1 text-xl font-semibold text-fg">
                      {
                        totalPts
                      }{" "}
                      pt
                    </p>

                  </div>

                  {/* Tickets */}

                  <div className="rounded-lg border border-line bg-surface p-4">

                    <span className="text-[11px] uppercase tracking-eyebrow text-fg-faint">
                      Tickets
                    </span>

                    <p className="mt-1 text-xl font-semibold text-fg">
                      {
                        acceptedTickets.length
                      }
                    </p>

                  </div>

                  {/* Capacity status */}

                  <div className="rounded-lg border border-line bg-surface p-4">

                    <span className="text-[11px] uppercase tracking-eyebrow text-fg-faint">
                      Capacité
                    </span>

                    <div className="mt-2 flex items-center gap-2">

                      {totalPts <=
                      realCapacity ? (
                        <>
                          <CheckCircle2
                            size={
                              18
                            }
                            className="text-ok"
                          />

                          <span className="text-sm font-semibold text-ok">
                            OK
                          </span>
                        </>
                      ) : (
                        <>
                          <AlertTriangle
                            size={
                              18
                            }
                            className="text-down"
                          />

                          <span className="text-sm font-semibold text-down">
                            Dépassée
                          </span>
                        </>
                      )}

                    </div>
                  </div>
                </div>

                {/* Ratio */}

                <div className="mt-4">

                  <div className="flex justify-between text-xs mb-1">

                    <span className="text-fg-faint">
                      Charge du sprint
                    </span>

                    <span className="text-fg-muted">
                      {
                        totalPts
                      }{" "}
                      /{" "}
                      {
                        realCapacity
                      }{" "}
                      pt
                    </span>

                  </div>

                  <div className="h-2 rounded-full bg-surface-2 overflow-hidden">

                    <div
                      className={
                        totalPts <=
                        realCapacity
                          ? "h-full bg-ok"
                          : "h-full bg-down"
                      }
                      style={{
                        width: `${Math.min(
                          100,
                          realCapacity >
                            0
                            ? (totalPts /
                                realCapacity) *
                                100
                            : 0
                        )}%`,
                      }}
                    />

                  </div>
                </div>

                {/* Summary */}

                {planResult.summary && (
                  <div className="mt-5 rounded-lg border border-line bg-surface p-4">

                    <p className="text-[11px] uppercase tracking-eyebrow text-fg-faint">
                      Résumé
                    </p>

                    <p className="mt-1 text-sm text-fg-muted">
                      {
                        planResult.summary
                      }
                    </p>

                  </div>
                )}

                {/* Risks */}

                {planResult.risks &&
                  planResult.risks.length >
                    0 && (
                    <div className="mt-5">

                      <p className="text-sm font-medium text-fg mb-2">
                        ⚠️ Risques identifiés
                      </p>

                      {planResult.risks.map(
                        (
                          risk,
                          index
                        ) => (
                          <div
                            key={
                              index
                            }
                            className="flex items-start gap-2 mb-1"
                          >

                            <AlertTriangle
                              size={
                                13
                              }
                              className="text-warn mt-0.5 shrink-0"
                            />

                            <p className="text-sm text-fg-muted">
                              {
                                risk
                              }
                            </p>

                          </div>
                        )
                      )}

                    </div>
                  )}

              </Panel>
            )}

            {/* ================================================= */}
            {/* TICKETS */}
            {/* ================================================= */}

            <Panel className="p-5">

              <div className="flex items-center justify-between mb-4">

                <div>

                  <p className="text-[11px] uppercase tracking-eyebrow text-fg-faint">
                    {
                      realSprintName
                    }
                  </p>

                  <h2 className="text-base font-semibold text-fg">
                    Tickets du sprint
                  </h2>

                </div>

                <span className="text-sm text-fg-muted">
                  {
                    totalPts
                  }{" "}
                  pt
                </span>

              </div>

              {tickets.length >
              0 ? (
                <div className="flex flex-col gap-3">

                  {tickets.map(
                    (
                      ticket,
                      index
                    ) => (
                      <div
                        key={
                          ticket.id ||
                          index
                        }
                        className={`flex items-center gap-3 rounded-xl border p-4 transition-all ${
                          ticket.accepted
                            ? "border-line bg-surface shadow-xs"
                            : "border-line bg-surface opacity-50"
                        }`}
                      >

                        {/* Checkbox */}

                        <button
                          type="button"
                          onClick={() =>
                            setTickets(
                              (
                                current
                              ) =>
                                current.map(
                                  (
                                    item,
                                    itemIndex
                                  ) =>
                                    itemIndex ===
                                    index
                                      ? {
                                          ...item,
                                          accepted:
                                            !item.accepted,
                                        }
                                      : item
                                )
                            )
                          }
                          className="shrink-0 text-fg-faint hover:text-ok transition-colors"
                        >
                          {ticket.accepted ? (
                            <CheckCircle2
                              size={
                                18
                              }
                              className="text-ok"
                            />
                          ) : (
                            <div className="h-[18px] w-[18px] rounded-full border-2 border-fg-faint" />
                          )}
                        </button>

                        {/* Info */}

                        <div className="flex-1 min-w-0">

                          <p className="text-sm font-medium text-fg truncate">
                            {
                              ticket.title
                            }
                          </p>

                          <div className="flex gap-2 mt-1">

                            <span className="text-xs text-fg-faint font-mono">
                              {
                                ticket.id
                              }
                            </span>

                            <span
                              className={`text-[10px] px-1.5 py-0.5 rounded font-medium ${
                                ticket.priority ===
                                "high"
                                  ? "text-down bg-down/10"
                                  : ticket.priority ===
                                    "medium"
                                  ? "text-warn bg-warn/10"
                                  : "text-fg-muted bg-surface-2"
                              }`}
                            >
                              {
                                ticket.priority
                              }
                            </span>

                            <span className="text-[10px] px-1.5 py-0.5 rounded font-medium text-accent-strong bg-accent-soft">
                              {
                                ticket.type
                              }
                            </span>

                          </div>

                        </div>

                        {/* Points */}

                        <div className="text-right shrink-0">

                          <span className="text-sm font-semibold text-fg">
                            {
                              ticket.points
                            }{" "}
                            pt
                          </span>

                        </div>

                      </div>
                    )
                  )}

                </div>
              ) : (
                <p className="text-fg-muted text-center py-8">
                  Aucun ticket généré.
                </p>
              )}

            </Panel>

            {/* ================================================= */}
            {/* ACTIONS */}
            {/* ================================================= */}

            <div className="flex items-center gap-3">

              <Button
                onClick={
                  validateAndCreateSprint
                }
                disabled={
                  acceptedTickets.length ===
                    0 ||
                  !createdSprintId
                }
                className="gap-2"
              >
                <Send
                  size={14}
                />

                Valider — confirmer le sprint
              </Button>

              <Button
                variant="outline"
                onClick={() => {
                  setStep(
                    "configure"
                  );
                  setTickets(
                    []
                  );
                  setPlanResult(
                    null
                  );
                  setCreatedSprintId(
                    null
                  );
                  setStreamLines(
                    []
                  );
                  setError(
                    null
                  );
                }}
                className="gap-1.5"
              >
                <RefreshCw
                  size={13}
                />

                Recommencer
              </Button>

            </div>

          </div>
        )}

        {/* ===================================================== */}
        {/* STEP 4 — DONE */}
        {/* ===================================================== */}

        {step ===
          "done" && (
          <Panel className="p-8 text-center">

            <CheckCircle2
              size={48}
              className="mx-auto mb-4 text-ok"
            />

            <h2 className="text-xl font-semibold text-fg">
              ✅ Sprint créé !
            </h2>

            <p className="mt-2 text-fg-muted">

              <span className="font-semibold">
                {
                  realSprintName
                }
              </span>

              {" — "}

              {
                acceptedTickets.length
              }{" "}
              tickets

              {" · "}

              {
                totalPts
              }{" "}
              pt

            </p>

            {createdSprintId && (
              <p className="mt-1 text-xs text-fg-faint font-mono">
                Sprint ID:{" "}
                {
                  createdSprintId
                }
              </p>
            )}

            <p className="mt-2 text-xs text-fg-faint">
              Sprint enregistré en DB · Tickets créés dans Jira KAN et associés au sprint
            </p>

            <div className="mt-6 flex justify-center gap-3">

              <Link href="/sprint">
                <Button className="gap-1.5">
                  Voir le Sprint Board
                </Button>
              </Link>

              <Link href="/sprint/risk">
                <Button
                  variant="outline"
                  className="gap-1.5"
                >
                  <AlertTriangle
                    size={14}
                  />

                  Risk Dashboard
                </Button>
              </Link>

              <Button
                variant="outline"
                onClick={() => {
                  setStep(
                    "configure"
                  );

                  setTickets(
                    []
                  );

                  setPlanResult(
                    null
                  );

                  setCreatedSprintId(
                    null
                  );

                  setStreamLines(
                    []
                  );

                  setError(
                    null
                  );
                }}
              >
                Nouveau sprint
              </Button>

            </div>

          </Panel>
        )}

      </div>
    </div>
  );
}
