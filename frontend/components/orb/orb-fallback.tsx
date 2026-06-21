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
          "radial-gradient(35% 35% at 38% 32%, hsl(28 100% 72% / 0.95), transparent 60%)," +
          "radial-gradient(60% 60% at 65% 70%, hsl(18 95% 52% / 0.85), transparent 70%)," +
          "radial-gradient(50% 50% at 50% 50%, hsl(22 96% 56% / 0.9), hsl(16 90% 40% / 0.6) 70%)",
        boxShadow: "0 0 40px hsl(22 96% 56% / 0.45)",
        filter: "blur(0.4px)",
      }}
    />
  );
}
