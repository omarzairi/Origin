"use client";

import { useEffect, useState } from "react";

export type ServiceStatus = "checking" | "ok" | "down";

export const SERVICES = [
  {
    id: "sprint-service",
    url: `${process.env.NEXT_PUBLIC_SPRINT_API_URL ?? "http://localhost:8001"}/health`,
    label: "Sprint Service",
    short: "sprint",
    area: "Sprint Intelligence",
  },
  {
    id: "knowledge-service",
    url: `${process.env.NEXT_PUBLIC_KNOWLEDGE_API_URL ?? "http://localhost:8002"}/health`,
    label: "Knowledge Service",
    short: "knowledge",
    area: "Knowledge & Meetings",
  },
  {
    id: "ai-orchestrator",
    url: `${process.env.NEXT_PUBLIC_AI_API_URL ?? "http://localhost:8003"}/health`,
    label: "AI Orchestrator",
    short: "orchestrator",
    area: "LangGraph · Multi-provider LLM",
  },
] as const;

/** Polls each service's /health once on mount. Centralizes what used to be
 *  duplicated across the nav, sidebar, and health grid. */
export function useServiceHealth() {
  const [statuses, setStatuses] = useState<Record<string, ServiceStatus>>({});

  useEffect(() => {
    SERVICES.forEach(({ id, url }) => {
      setStatuses((s) => ({ ...s, [id]: "checking" }));
      fetch(url, { cache: "no-store" })
        .then((r) => setStatuses((s) => ({ ...s, [id]: r.ok ? "ok" : "down" })))
        .catch(() => setStatuses((s) => ({ ...s, [id]: "down" })));
    });
  }, []);

  const values = Object.values(statuses);
  const ready = values.length === SERVICES.length;
  const up = values.filter((s) => s === "ok").length;
  const anyDown = values.some((s) => s === "down");
  const allOk = ready && up === SERVICES.length;

  return { statuses, up, total: SERVICES.length, allOk, anyDown, ready };
}
