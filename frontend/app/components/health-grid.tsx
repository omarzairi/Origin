"use client";

import { Panel, StatusDot } from "@/components/ui/console";
import { SERVICES, useServiceHealth, type ServiceStatus } from "@/lib/services";

const LABEL: Record<ServiceStatus, string> = {
  ok: "Operational",
  down: "Offline",
  checking: "Checking",
};

const TONE: Record<ServiceStatus, string> = {
  ok: "text-ok",
  down: "text-down",
  checking: "text-fg-muted",
};

export function HealthGrid() {
  const { statuses } = useServiceHealth();

  return (
    <div className="grid gap-4 sm:grid-cols-3">
      {SERVICES.map(({ id, label, area, url }) => {
        const status = statuses[id] ?? "checking";
        const endpoint = url.replace(/^https?:\/\//, "");
        return (
          <Panel key={id} className="flex flex-col gap-4 p-5">
            <div className="flex items-center justify-between">
              <p className="text-sm font-semibold text-fg">{label}</p>
              <span className={`inline-flex items-center gap-1.5 text-xs font-medium ${TONE[status]}`}>
                <StatusDot status={status} />
                {LABEL[status]}
              </span>
            </div>
            <p className="text-sm leading-relaxed text-fg-muted">{area}</p>
            <p className="mt-auto font-mono text-xs text-fg-faint">{endpoint}</p>
          </Panel>
        );
      })}
    </div>
  );
}
