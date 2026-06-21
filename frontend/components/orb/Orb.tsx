"use client";

import dynamic from "next/dynamic";
import { cn } from "@/lib/utils";
import { usePrefersReducedMotion } from "@/lib/use-prefers-reduced-motion";
import { OrbFallback } from "./orb-fallback";

const OrbScene = dynamic(() => import("./orb-scene"), { ssr: false });

export function Orb({
  size,
  intensity = "idle",
  className,
}: {
  size: number;
  intensity?: "idle" | "active";
  className?: string;
}) {
  const reduced = usePrefersReducedMotion();
  return (
    <div
      className={cn("relative grid place-items-center", className)}
      style={{ width: size, height: size }}
    >
      <div className="orb-halo absolute inset-[12%] rounded-full" aria-hidden />
      {reduced ? <OrbFallback size={size * 0.78} /> : <OrbScene intensity={intensity} />}
    </div>
  );
}
