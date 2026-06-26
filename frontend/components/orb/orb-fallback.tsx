import { cn } from "@/lib/utils";

/** Soft, glossy multicolor orb — the friendly "intelligence" mark.
 *  Pure CSS (server-safe, no WebGL): a slowly drifting holographic gradient
 *  under a glassy bead highlight, with a colored bloom. Scales with `size`;
 *  `active` spins a touch faster to read as "thinking". Motion is disabled
 *  under prefers-reduced-motion (see globals.css). */
export function OrbFallback({
  size,
  intensity = "idle",
  className,
}: {
  size: number;
  intensity?: "idle" | "active";
  className?: string;
}) {
  const blur = Math.max(2, Math.round(size * 0.09));
  const glow = Math.round(size * 0.34);
  const lift = Math.round(size * 0.06);

  return (
    <div
      data-testid="orb-fallback"
      aria-hidden
      className={cn("orb-breathe relative overflow-hidden rounded-full", className)}
      style={{
        width: size,
        height: size,
        boxShadow: `0 ${lift}px ${glow}px hsl(24 100% 56% / 0.34), 0 0 ${Math.round(
          glow * 0.7,
        )}px hsl(286 90% 66% / 0.22)`,
      }}
    >
      {/* drifting holographic body */}
      <div
        className={intensity === "active" ? "orb-spin-fast" : "orb-spin"}
        style={{
          position: "absolute",
          inset: "-30%",
          borderRadius: "9999px",
          filter: `blur(${blur}px)`,
          background:
            "conic-gradient(from 210deg, #5B9BFF, #A07CFF, #FF73C2, #FF9248," +
            " #FFC861, #FF73C2, #A07CFF, #5B9BFF)",
        }}
      />
      {/* glassy bead highlight + soft underside depth */}
      <div
        className="absolute inset-0 rounded-full"
        style={{
          background:
            "radial-gradient(42% 42% at 30% 26%, hsl(0 0% 100% / 0.78), hsl(0 0% 100% / 0) 60%)",
          boxShadow: `inset 0 ${-lift}px ${Math.round(
            size * 0.16,
          )}px hsl(266 55% 28% / 0.20)`,
        }}
      />
    </div>
  );
}
