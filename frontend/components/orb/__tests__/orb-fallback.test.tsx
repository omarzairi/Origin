import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { OrbFallback } from "@/components/orb/orb-fallback";

describe("OrbFallback", () => {
  it("renders a sized sphere element", () => {
    render(<OrbFallback size={120} />);
    const el = screen.getByTestId("orb-fallback");
    expect(el).toBeTruthy();
    expect(el.style.width).toBe("120px");
    expect(el.style.height).toBe("120px");
  });
});
