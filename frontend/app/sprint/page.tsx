"use client";

import { useEffect, useState, useCallback } from "react";
import {
  CheckCircle,
  Clock,
  Zap,
  RefreshCw,
  ExternalLink,
} from "lucide-react";

import {
  getActiveSprint,
  getSprintMetrics,
  getJiraBoard,
} from "@/lib/api/sprint";

import type { Sprint, SprintMetrics } from "@/lib/api/types";

export default function SprintPage() {
  const [sprint, setSprint] = useState<Sprint | null>(null);
  const [metrics, setMetrics] = useState<SprintMetrics | null>(null);
  const [tickets, setTickets] = useState<any[]>([]);

  const [loading, setLoading] = useState(true);
  const [syncing, setSyncing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);

    try {
      // Sync Jira → PostgreSQL
      setSyncing(true);

      await fetch(
        "http://localhost:8001/api/v1/jira/sync-sprint-tickets?project_key=SCRUM"
      ).catch(() => {});

      setSyncing(false);

      // Charge toutes les données en parallèle
      const [sprintData, metricsData, boardData] = await Promise.all([
        getActiveSprint("default").catch(() => null),
        getSprintMetrics("default").catch(() => null),
        getJiraBoard().catch(() => null),
      ]);

      setSprint(sprintData);
      setMetrics(metricsData);

      // Tickets depuis Jira directement
      if (boardData?.projects) {
        const allTickets: any[] = [];

        for (const project of boardData.projects) {
          if (project.issues) {
            allTickets.push(...project.issues);
          }
        }

        setTickets(allTickets);
      } else {
        setTickets([]);
      }
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Erreur de chargement"
      );
    } finally {
      setLoading(false);
      setSyncing(false);
    }
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  // Calcul des métriques depuis les tickets Jira
  const todoTickets = tickets.filter(
    (t) => t.fields?.status?.name === "To Do"
  );

  const inProgressTickets = tickets.filter(
    (t) => t.fields?.status?.name === "In Progress"
  );

  const doneTickets = tickets.filter(
    (t) => t.fields?.status?.name === "Done"
  );

  const totalPoints = tickets.reduce(
    (sum, t) => sum + (t.fields?.customfield_10016 || 0),
    0
  );

  const completedPoints = doneTickets.reduce(
    (sum, t) => sum + (t.fields?.customfield_10016 || 5),
    0
  );

  const progressPercent =
    totalPoints > 0
      ? Math.round((completedPoints / totalPoints) * 100)
      : 0;

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#F5F0E8]">
        <div className="text-center">
          <div className="mx-auto mb-4 h-12 w-12 animate-spin rounded-full border-b-2 border-[#A67C52]" />

          <p className="text-sm text-[#806F5B]">
            {syncing
              ? "Synchronisation Jira en cours..."
              : "Chargement du sprint..."}
          </p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-screen bg-[#F5F0E8] p-6">
        <div className="rounded-xl border border-red-200 bg-red-50 p-4">
          <p className="text-red-700">❌ {error}</p>

          <button
            onClick={loadData}
            className="mt-3 rounded-lg bg-[#A67C52] px-4 py-2 text-sm text-white transition-colors hover:bg-[#8F6845]"
          >
            Réessayer
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[#F5F0E8] p-6 text-[#3E3428]">
      {/* Header */}
      <div className="mb-6 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          

          <h1 className="text-2xl font-semibold text-[#3E3428]">
             Sprint Board
          </h1>

    
        </div>

        <button
          onClick={loadData}
          disabled={loading}
          className="
            flex items-center gap-2
            self-start rounded-lg
            border border-[#8F6845]
            bg-[#A67C52]
            px-4 py-2
            text-sm font-medium text-white
            shadow-sm transition-colors
            hover:bg-[#8F6845]
            disabled:opacity-50
            sm:self-auto
          "
        >
          <RefreshCw
            className={`h-4 w-4 ${
              loading || syncing ? "animate-spin" : ""
            }`}
          />

          {syncing ? "Synchronisation..." : "Sync Jira"}
        </button>
      </div>

      {/* Sprint information */}
    
      {/* Métriques */}
      <div className="mb-6 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {/* Tickets total */}
        <div className="rounded-xl border border-[#E4D8C8] bg-[#FFFDF8] p-4 shadow-sm">
          <div className="mb-2 flex items-center gap-2">
            <Clock className="h-4 w-4 text-[#A67C52]" />

            <p className="text-sm text-[#806F5B]">
              Tickets total
            </p>
          </div>

          <p className="text-3xl font-bold text-[#3E3428]">
            {tickets.length}
          </p>

          <p className="mt-1 text-xs text-[#9A8974]">
            {todoTickets.length} à faire ·{" "}
            {inProgressTickets.length} en cours ·{" "}
            {doneTickets.length} terminés
          </p>
        </div>

        {/* Points complétés */}
        <div className="rounded-xl border border-[#E4D8C8] bg-[#FFFDF8] p-4 shadow-sm">
          <div className="mb-2 flex items-center gap-2">
            <CheckCircle className="h-4 w-4 text-[#6E8B65]" />

            <p className="text-sm text-[#806F5B]">
              Points complétés
            </p>
          </div>

          <p className="text-3xl font-bold text-[#6E8B65]">
            {completedPoints}
          </p>

          <p className="mt-1 text-xs text-[#9A8974]">
            sur {totalPoints} planifiés
          </p>
        </div>

        {/* Progression */}
        <div className="rounded-xl border border-[#E4D8C8] bg-[#FFFDF8] p-4 shadow-sm">
          <div className="mb-2 flex items-center gap-2">
            <Zap className="h-4 w-4 text-[#B58B5A]" />

            <p className="text-sm text-[#806F5B]">
              Progression
            </p>
          </div>

          <p className="text-3xl font-bold text-[#A67C52]">
            {progressPercent}%
          </p>

          <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-[#E8DED0]">
            <div
              className="h-1.5 rounded-full bg-[#B58B5A] transition-all"
              style={{ width: `${progressPercent}%` }}
            />
          </div>
        </div>
      </div>

      {/* Kanban Board */}
      <div className="mb-6 grid grid-cols-1 gap-4 md:grid-cols-3">
        {/* To Do */}
        <div className="rounded-xl border border-[#E4D8C8] bg-[#FFFDF8] p-4 shadow-sm">
          <h3 className="mb-3 flex items-center gap-2 font-medium text-[#5F5040]">
            <span className="h-2 w-2 rounded-full bg-[#B8AA98]" />

            To Do

            <span className="ml-auto text-sm text-[#9A8974]">
              {todoTickets.length}
            </span>
          </h3>

          <div className="space-y-2">
            {todoTickets.map((ticket) => (
              <TicketCard
                key={ticket.id}
                ticket={ticket}
              />
            ))}

            {todoTickets.length === 0 && (
              <p className="py-4 text-center text-sm text-[#B0A293]">
                Aucun ticket
              </p>
            )}
          </div>
        </div>

        {/* In Progress */}
        <div className="rounded-xl border border-[#D8C4A8] bg-[#FFFDF8] p-4 shadow-sm">
          <h3 className="mb-3 flex items-center gap-2 font-medium text-[#8F6845]">
            <span className="h-2 w-2 animate-pulse rounded-full bg-[#B58B5A]" />

            In Progress

            <span className="ml-auto text-sm text-[#A67C52]">
              {inProgressTickets.length}
            </span>
          </h3>

          <div className="space-y-2">
            {inProgressTickets.map((ticket) => (
              <TicketCard
                key={ticket.id}
                ticket={ticket}
              />
            ))}

            {inProgressTickets.length === 0 && (
              <p className="py-4 text-center text-sm text-[#B0A293]">
                Aucun ticket
              </p>
            )}
          </div>
        </div>

        {/* Done */}
        <div className="rounded-xl border border-[#C9D5C3] bg-[#FFFDF8] p-4 shadow-sm">
          <h3 className="mb-3 flex items-center gap-2 font-medium text-[#5E7657]">
            <span className="h-2 w-2 rounded-full bg-[#7C9A73]" />

            Done

            <span className="ml-auto text-sm text-[#6E8B65]">
              {doneTickets.length}
            </span>
          </h3>

          <div className="space-y-2">
            {doneTickets.map((ticket) => (
              <TicketCard
                key={ticket.id}
                ticket={ticket}
              />
            ))}

            {doneTickets.length === 0 && (
              <p className="py-4 text-center text-sm text-[#B0A293]">
                Aucun ticket
              </p>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

function TicketCard({ ticket }: { ticket: any }) {
  const fields = ticket.fields || {};

  const status = fields.status?.name || "";
  const points = fields.customfield_10016 || 0;
  const priority = fields.priority?.name || "Medium";
  const assignee = fields.assignee?.displayName || "Non assigné";
  const summary = fields.summary || "";

  return (
    <div className="rounded-lg border border-[#E6DBCC] bg-[#FAF7F1] p-3 transition-colors hover:border-[#CBB393] hover:shadow-sm">
      <div className="mb-1.5 flex items-start justify-between gap-2">
        <a
          href={`https://jirainexus.atlassian.net/browse/${ticket.key}`}
          target="_blank"
          rel="noopener noreferrer"
          className="flex items-center gap-1 font-mono text-xs text-[#A67C52] hover:text-[#805D3B]"
        >
          {ticket.key}

          <ExternalLink className="h-3 w-3" />
        </a>

        {points > 0 && (
          <span className="rounded-full bg-[#EDE3D5] px-2 py-0.5 text-xs text-[#705E4A]">
            {points}pts
          </span>
        )}
      </div>

      <p className="mb-2 line-clamp-2 text-sm text-[#4A3E32]">
        {summary}
      </p>

      {status && (
        <div className="mb-2">
          <span className="inline-flex rounded-full bg-[#EFE7DC] px-2 py-0.5 text-[11px] text-[#806F5B]">
            {status}
          </span>
        </div>
      )}

      <div className="flex items-center justify-between gap-2">
        <span className="max-w-[120px] truncate text-xs text-[#806F5B]">
          {assignee}
        </span>

        <span
          className={`rounded-full px-2 py-0.5 text-xs ${
            priority === "Highest" || priority === "High"
              ? "bg-[#F4E1D8] text-[#A44F36]"
              : priority === "Medium"
              ? "bg-[#F1E7D4] text-[#9A7438]"
              : priority === "Low" || priority === "Lowest"
              ? "bg-[#E9F0E6] text-[#5E7657]"
              : "bg-[#EDE8E0] text-[#807568]"
          }`}
        >
          {priority}
        </span>
      </div>
    </div>
  );
}