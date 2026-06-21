import type { ComponentPropsWithoutRef, ReactNode } from "react";
import { cn } from "@/lib/utils";
import { OrbFallback } from "@/components/orb/orb-fallback";

/* ------------------------------------------------------------------ *
 * Shared primitives. Pure / server-safe (no hooks, no handlers) so
 * pages compose them freely. Visual language: clean light surfaces,
 * crisp hairline borders, soft depth, one warm accent (orange).
 * ------------------------------------------------------------------ */

/** The origin mark — a signal source: ring with a warm accent core
 *  and four cardinal ticks. The one piece of brand iconography. */
export function Mark({ size = 22, className }: { size?: number; className?: string }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      className={className}
      aria-hidden="true"
    >
      <circle cx="12" cy="12" r="8.4" stroke="currentColor" strokeWidth="1.5" opacity="0.45" />
      <path
        d="M12 1.6v3M12 19.4v3M1.6 12h3M19.4 12h3"
        stroke="currentColor"
        strokeWidth="1.5"
        strokeLinecap="round"
        opacity="0.7"
      />
      <circle cx="12" cy="12" r="3.4" className="fill-accent" />
    </svg>
  );
}

export function Wordmark({ className }: { className?: string }) {
  return (
    <span className={cn("flex items-center gap-2.5", className)}>
      <OrbFallback size={20} />
      <span className="text-[15px] font-semibold tracking-tight text-fg">Origin</span>
    </span>
  );
}

/** Small uppercase section label (sans, not mono). Quiet by default —
 *  the accent is reserved for actions, not headings. */
export function Eyebrow({ children, className, ...props }: ComponentPropsWithoutRef<"p">) {
  return (
    <p
      className={cn(
        "text-xs font-semibold uppercase tracking-eyebrow text-fg-muted",
        className,
      )}
      {...props}
    >
      {children}
    </p>
  );
}

export function Panel({ className, children, ...props }: ComponentPropsWithoutRef<"div">) {
  return (
    <div
      className={cn("rounded-xl border border-line bg-surface shadow-sm", className)}
      {...props}
    >
      {children}
    </div>
  );
}

type DotState = "ok" | "down" | "checking" | "idle";

const DOT: Record<DotState, string> = {
  ok: "bg-ok",
  down: "bg-down",
  checking: "bg-warn",
  idle: "bg-fg-faint",
};

/** Status indicator. "ok" gets a live ping; "checking" pulses. */
export function StatusDot({ status, className }: { status: DotState; className?: string }) {
  return (
    <span className={cn("relative flex h-2 w-2 flex-shrink-0", className)}>
      {status === "ok" && (
        <span className="status-ping absolute inline-flex h-full w-full rounded-full bg-ok opacity-60" />
      )}
      <span
        className={cn(
          "relative inline-flex h-2 w-2 rounded-full",
          DOT[status],
          status === "checking" && "animate-pulse",
        )}
      />
    </span>
  );
}

/** A labeled stat. */
export function Metric({
  value,
  label,
  className,
}: {
  value: ReactNode;
  label: string;
  className?: string;
}) {
  return (
    <div className={className}>
      <div className="text-2xl font-semibold tracking-tight text-fg tabular-nums">{value}</div>
      <div className="mt-1 text-sm text-fg-muted">{label}</div>
    </div>
  );
}
