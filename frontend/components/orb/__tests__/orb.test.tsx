import { render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { Orb } from "@/components/orb/Orb";

function mockReducedMotion(matches: boolean) {
  vi.stubGlobal(
    "matchMedia",
    vi.fn().mockImplementation((query: string) => ({
      matches,
      media: query,
      addEventListener: vi.fn(),
      removeEventListener: vi.fn(),
      addListener: vi.fn(),
      removeListener: vi.fn(),
    })),
  );
}

afterEach(() => vi.unstubAllGlobals());

describe("Orb", () => {
  it("renders the CSS fallback when reduced-motion is set", () => {
    mockReducedMotion(true);
    render(<Orb size={100} />);
    expect(screen.getByTestId("orb-fallback")).toBeTruthy();
  });
});
