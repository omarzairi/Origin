"use client";

import { useEffect, useState } from "react";

type ServiceState = "checking" | "ok" | "down";

const SERVICES = [
  { name: "sprint-service", url: "http://localhost:8001/health", area: "Sprint Intelligence" },
  { name: "knowledge-service", url: "http://localhost:8002/health", area: "Knowledge & Meetings" },
  { name: "ai-orchestrator", url: "http://localhost:8003/health", area: "AI orchestration" },
];

function StatusDot({ state }: { state: ServiceState }) {
  const color =
    state === "ok" ? "bg-emerald-400" : state === "down" ? "bg-rose-500" : "bg-amber-400";
  return <span className={`inline-block h-2.5 w-2.5 rounded-full ${color}`} />;
}

export function HealthGrid() {
  const [states, setStates] = useState<Record<string, ServiceState>>({});

  useEffect(() => {
    SERVICES.forEach(({ name, url }) => {
      setStates((s) => ({ ...s, [name]: "checking" }));
      fetch(url, { cache: "no-store" })
        .then((r) => setStates((s) => ({ ...s, [name]: r.ok ? "ok" : "down" })))
        .catch(() => setStates((s) => ({ ...s, [name]: "down" })));
    });
  }, []);

  return (
    <ul className="grid gap-3 sm:grid-cols-3">
      {SERVICES.map(({ name, area }) => (
        <li
          key={name}
          className="flex items-center gap-3 rounded-lg border border-slate-800 bg-slate-900/50 px-4 py-3"
        >
          <StatusDot state={states[name] ?? "checking"} />
          <div className="min-w-0">
            <p className="truncate text-sm font-medium">{name}</p>
            <p className="text-xs text-slate-500">{area}</p>
          </div>
        </li>
      ))}
    </ul>
  );
}
