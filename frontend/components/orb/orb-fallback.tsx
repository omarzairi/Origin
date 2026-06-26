import { cn } from "@/lib/utils";

/** Soft, glossy multicolor orb — the friendly "intelligence" mark.
 *  Pure CSS (server-safe, no WebGL): two counter-churning holographic
 *  gradients ("smoke") under a glassy bead, wrapped in a pulsing multicolor
 *  bloom. `active` churns + pulses faster to read as "talking". Motion is
 *  disabled under prefers-reduced-motion (see globals.css). */
const SMOKE_A =
  "conic-gradient(from 210deg, #5B9BFF, #A07CFF, #FF73C2, #FF9248, #FFC861, #FF73C2, #A07CFF, #5B9BFF)";
const SMOKE_B =
  "conic-gradient(from 40deg, #6FE3D0, #5B9BFF, #C46BFF, #FF6FB3, #FF9248, #6FE3D0)";
const BLOOM =
  "conic-gradient(from 0deg, #FF8A3D, #FF73C2, #A07CFF, #5B9BFF, #6FE3D0, #FFC861, #FF8A3D)";

export function OrbFallback({
  size,
  intensity = "idle",
  className,
}: {
  size: number;
  intensity?: "idle" | "active";
  className?: string;
}) {
  const active = intensity === "active";
  const blur = Math.max(2, Math.round(size * 0.1));
  const bloomBlur = Math.max(4, Math.round(size * 0.16));
  const depth = Math.round(size * 0.06);

  return (
    <div
      data-testid="orb-fallback"
      aria-hidden
      className={cn("relative rounded-full", className)}
      style={{ width: size, height: size }}
    >
      {/* multicolor bloom — a soft, fast-pulsing colored halo around the orb */}
      <div
        className={active ? "orb-glow--fast" : "orb-glow"}
        style={{
          position: "absolute",
          inset: "-24%",
          borderRadius: "9999px",
          background: BLOOM,
          filter: `blur(${bloomBlur}px)`,
        }}
      />
      {/* clipped body: two counter-churning smoke layers under a glassy bead */}
      <div className="absolute inset-0 overflow-hidden rounded-full">
        <div
          className={active ? "orb-churn--fast" : "orb-churn"}
          style={{
            position: "absolute",
            inset: "-30%",
            borderRadius: "9999px",
            background: SMOKE_A,
            filter: `blur(${blur}px)`,
          }}
        />
        <div
          className={active ? "orb-churn-rev--fast" : "orb-churn-rev"}
          style={{
            position: "absolute",
            inset: "-30%",
            borderRadius: "9999px",
            background: SMOKE_B,
            filter: `blur(${blur}px)`,
            mixBlendMode: "screen",
            opacity: 0.72,
          }}
        />
        <div
          className="absolute inset-0 rounded-full"
          style={{
            background:
              "radial-gradient(42% 42% at 30% 26%, hsl(0 0% 100% / 0.8), hsl(0 0% 100% / 0) 60%)",
            boxShadow: `inset 0 ${-depth}px ${Math.round(size * 0.16)}px hsl(266 55% 28% / 0.22)`,
          }}
        />
      </div>
    </div>
  );
}
