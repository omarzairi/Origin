# Soft-Luminous Redesign + 3D AI Orb — Design

**Date:** 2026-06-21
**Area:** Knowledge & Meetings (frontend only)
**Status:** Approved for planning
**Builds on:** the frontend wiring slice (merged) — all four surfaces are live against real backends

## Goal

A soft-luminous visual refresh across every page, anchored by a reusable **3D "AI orb"** — a
breathing, smoky, Siri-like signal of Origin's intelligence. This slice changes aesthetics and adds
one new visual component; it does not change data flow or backend behavior. The app already has a
strong Linear×Stripe token system, an animated hero, and live data — this evolves that base rather
than replacing it.

## Scope

**In:**
- A reusable client-only **Orb** component (Three.js shader orb) with a CSS fallback, lazy-loaded,
  reduced-motion-aware, rendered at multiple sizes and two intensities.
- Orb integration in four spots: Home hero (large), Chat empty-state (medium), agent "thinking"
  loading states (small, on Meetings / PM / Chat), and the nav brand mark (tiny, CSS fallback).
- A design-system refresh applied to all pages: softer shadows, larger radii, warm gradient-mesh /
  "aura" backdrops, lightly glassy surfaces, refined motion — all gated by reduced-motion and
  keeping the single warm-orange accent + light/dark.

**Out (deferred):** a real RAG-answer chat agent (chat stays search-only), auth/JWT, sprint-service
surfaces, audio for the orb, `postprocessing`-based bloom, and mobile-specific orb tuning beyond the
reduced-motion fallback.

## Why these boundaries

- **Lazy, client-only orb.** Three.js must never enter the server bundle or the initial JS payload;
  `next/dynamic({ ssr: false })` + a static fallback keeps first paint fast and SSR correct.
- **Nav uses the CSS fallback, not WebGL.** A real WebGL context on every page (the nav is global)
  is wasteful and risks hitting browser context limits; the tiny nav mark doesn't need true 3D.
- **CSS halo, not postprocessing bloom.** A radial-gradient glow behind the canvas gives the smoky
  look without the heavier `@react-three/postprocessing` dependency.
- **Evolve, don't replace, the token system.** The existing `globals.css` tokens and Tailwind
  config are good; softening them is lower-risk than a rewrite and preserves the brand.
- **Single warm-orange accent.** The gradient uses orange at two lightnesses so the design stays
  mono-accent and on-brand (the product must not read as generic "AI-slop").

## Architecture

```
frontend/components/orb/
  Orb.tsx          public API; lazy-loads the scene (ssr:false); renders OrbFallback until
                   loaded AND whenever prefers-reduced-motion is set
  orb-scene.tsx    @react-three/fiber <Canvas>: icosphere + custom shader; useFrame drives time
  orb-shaders.ts   GLSL: vertex (curl/simplex-noise displacement along normals),
                   fragment (fresnel rim + warm-orange gradient)
  orb-fallback.tsx pure-CSS smoky gradient sphere (no WebGL) — SSR / reduced-motion / nav

frontend/lib/use-prefers-reduced-motion.ts   hook → boolean (SSR-safe; matchMedia)
```

`<Orb size={number} intensity="idle"|"active" className?>`:
- `size` — pixel diameter; the same component serves the hero (large) down to the nav (tiny).
- `intensity` — `"idle"` (gentle breathing/rotation) vs `"active"` (faster churn while an agent
  runs). Drives shader uniforms (displacement amplitude, time scale).
- The smoky glow is a CSS radial-gradient halo element behind the `<Canvas>`, not a shader pass.

**Performance guardrails:** `dpr` capped (≈`[1, 1.5]`); the render loop pauses when the document is
hidden (`visibilitychange`) and when reduced-motion is set (fallback renders instead); the nav mark
uses `OrbFallback` so no per-page WebGL context is created; in normal navigation at most one WebGL
orb is mounted at a time (routes/loading states are mutually exclusive).

## Design-system refresh

Evolve `frontend/app/globals.css` tokens + `frontend/tailwind.config.ts`, applied across Home,
Knowledge, Meetings, PM, Chat, nav, and the shared primitives (`Panel`, `Button`):
- **Depth:** larger-blur, lower-alpha layered shadows (`--shadow-*`); slightly larger `--radius`.
- **Aura / smoky backdrops:** new warm gradient-mesh utilities behind the hero and AI sections,
  building on the existing `.hero-glow`.
- **Glass:** lightly translucent surfaces + `backdrop-blur` for the nav and key cards.
- **Motion:** refine existing `reveal`/`rise` keyframes; all motion gated by reduced-motion.
- Keep light/dark parity and the single warm-orange accent (gradient = orange at two lightnesses).

## Testing

WebGL does not run under jsdom, so automated tests cover the testable seams, not the rendered scene:
- `use-prefers-reduced-motion` hook (mocked `matchMedia` → returns the media state; SSR-safe default).
- `<Orb>` renders `OrbFallback` when reduced-motion is set / before the scene loads (the WebGL scene
  is excluded from jsdom tests).
- The shader scene is verified **manually in-browser**.
- Gates per task: `npx tsc --noEmit`, `npm run lint`, `npx vitest run`, and **`npm run build`**
  (catches SSR / dynamic-import regressions from the new client-only deps). Existing Vitest API-client
  tests must stay green.

## Infra / deps

- Frontend runtime deps (lazy-loaded, code-split out of the initial bundle): `three`,
  `@react-three/fiber`, `@react-three/drei`. `three` ships its own types. No backend changes.
- No new env vars. No new compose services.

## Milestone decomposition (for the plan)

1. Design-system token refresh (shadows, radius, glass + aura utilities, motion) — visual foundation
   applied to globals/tailwind and the shared primitives.
2. `use-prefers-reduced-motion` hook + `OrbFallback` (CSS smoky sphere) (+ tests).
3. WebGL `orb-scene` (shader orb) + `Orb` wrapper (dynamic import, fallback, intensity) + the three
   deps (+ fallback-render test; build gate).
4. Integrate the orb into the Home hero (large, idle).
5. Integrate the orb into the Chat empty-state (medium, idle) and the agent "thinking" states
   (small, active) on Meetings / PM / Chat.
6. Nav brand-mark orb (tiny CSS fallback) + final glass/aura polish pass across the pages.

Each milestone leaves the app building and runnable; the orb degrades to the CSS fallback everywhere
if WebGL or motion is unavailable.
