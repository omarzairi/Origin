"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Wordmark } from "@/components/ui/console";
import { ThemeToggle } from "@/components/theme-toggle";
import { useServiceHealth } from "@/lib/services";

const NAV = [
  { href: "/knowledge", label: "Knowledge" },
  { href: "/meetings", label: "Meetings" },
  { href: "/pm", label: "Planning" },
  { href: "/sprint", label: "Sprint" },
  { href: "/sprint/standup", label: "Standup" },   // ← AJOUTÉ
  { href: "/chat", label: "Chat" },
];

function HealthPill() {
  const { up, total, allOk, anyDown, ready } = useServiceHealth();

  const { dot, text } = !ready
    ? { dot: "bg-fg-faint animate-pulse", text: "Checking…" }
    : allOk
      ? { dot: "bg-ok", text: "All systems operational" }
      : anyDown
        ? { dot: "bg-down", text: "Service down" }
        : { dot: "bg-warn", text: `${up}/${total} services up` };

  return (
    <span
      className="hidden items-center gap-2 rounded-full border border-line bg-surface px-3 py-1 text-xs text-fg-muted shadow-xs sm:inline-flex"
      title="Service health"
    >
      <span className={`h-1.5 w-1.5 rounded-full ${dot}`} />
      {text}
    </span>
  );
}

export function TopNav() {
  const pathname = usePathname();

  return (
    <header className="glass sticky top-0 z-30 border-b border-line">
      <div className="mx-auto flex h-16 max-w-6xl items-center gap-6 px-5 md:px-8">
        <Link
          href="/"
          className="rounded-md focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/50"
        >
          <Wordmark />
        </Link>

        <nav className="flex flex-1 items-center gap-1">
          {NAV.map(({ href, label }) => {
            const active = pathname === href || pathname.startsWith(`${href}/`);
            return (
              <Link
                key={href}
                href={href}
                className={`rounded-md px-3 py-1.5 text-sm font-medium transition-colors ${
                  active
                    ? "bg-surface-2 text-fg"
                    : "text-fg-muted hover:bg-surface-2/70 hover:text-fg"
                }`}
              >
                {label}
              </Link>
            );
          })}
        </nav>

        <div className="flex items-center gap-3">
          <HealthPill />
          <ThemeToggle />
        </div>
      </div>
    </header>
  );
}