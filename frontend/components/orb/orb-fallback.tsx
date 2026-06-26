import { cn } from "@/lib/utils";

/** Pure-CSS smoky sphere — the orb's fallback for reduced-motion, SSR, and the nav.
 *  No WebGL. A warm radial core with layered washes; breathes unless reduced-motion. */
export function OrbFallback({ size, className }: { size: number; className?: string }) {
  return (
    <div
      data-testid="orb-fallback"
      aria-hidden
      className={cn("orb-breathe rounded-full", className)}
      style={{
        width: size,
        height: size,
        background:
          "radial-gradient(35% 35% at 38% 32%, hsl(34 100% 82% / 0.97), transparent 60%)," +
          "radial-gradient(60% 60% at 65% 70%, hsl(24 100% 60% / 0.9), transparent 70%)," +
          "radial-gradient(50% 50% at 50% 50%, hsl(26 100% 62% / 0.92), hsl(20 100% 50% / 0.7) 70%)",
        boxShadow: "0 0 44px hsl(24 100% 58% / 0.5)",
        filter: "blur(0.4px)",
      }}
    />
  );
}
