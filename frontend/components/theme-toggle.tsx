"use client";

import { useEffect, useState } from "react";
import { useTheme } from "next-themes";
import { Sun, Moon, MonitorDot } from "lucide-react";

const ORDER = ["system", "light", "dark"] as const;
const ICON = { system: MonitorDot, light: Sun, dark: Moon } as const;
const NEXT_LABEL = { system: "light", light: "dark", dark: "system" } as const;

export function ThemeToggle() {
  const { theme, setTheme } = useTheme();
  const [mounted, setMounted] = useState(false);
  useEffect(() => setMounted(true), []);

  // Placeholder keeps layout stable before hydration (avoids icon flash).
  if (!mounted) {
    return <span aria-hidden className="h-9 w-9 rounded-lg border border-line" />;
  }

  const current = (ORDER.includes(theme as never) ? theme : "system") as keyof typeof ICON;
  const Icon = ICON[current];

  return (
    <button
      type="button"
      onClick={() => setTheme(NEXT_LABEL[current])}
      aria-label={`Theme: ${current}. Switch to ${NEXT_LABEL[current]}.`}
      title={`Theme — ${current}`}
      className="flex h-9 w-9 items-center justify-center rounded-lg border border-line text-fg-muted transition-colors hover:border-line-strong hover:bg-surface-2 hover:text-fg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/50"
    >
      <Icon size={16} strokeWidth={1.75} />
    </button>
  );
}
