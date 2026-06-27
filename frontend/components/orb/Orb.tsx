import { cn } from "@/lib/utils";
import { OrbFallback } from "./orb-fallback";

/** The intelligence mark used across Origin — home hero, chat, agent
 *  thinking states. A soft multicolor gradient orb; `active` reads as
 *  "thinking". Server-safe and dependency-free. */
export function Orb({
  size,
  intensity = "idle",
  className,
}: {
  size: number;
  intensity?: "idle" | "active";
  className?: string;
}) {
  return (
    <div
      className={cn("relative grid place-items-center", className)}
      style={{ width: size, height: size }}
    >
      <OrbFallback size={size} intensity={intensity} />
    </div>
  );
}
