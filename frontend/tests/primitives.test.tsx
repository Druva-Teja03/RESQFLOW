import React from "react";
import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { AlertTriangle } from "lucide-react";
import {
  ErrorState,
  KpiCard,
  SourceBadge,
  StatusBadge,
} from "@/components/ui/primitives";

describe("RESQFLOW UI Primitives", () => {
  it("renders StatusBadge and SourceBadge with clear labels", () => {
    render(
      <div>
        <StatusBadge value="CRITICAL" />
        <SourceBadge source="SIMULATED" />
      </div>
    );
    expect(screen.getByText("CRITICAL")).toBeTruthy();
    expect(screen.getByText("SIMULATED")).toBeTruthy();
  });

  it("renders KpiCard with metric and subtext", () => {
    render(
      <KpiCard
        label="Active Disasters"
        value={4}
        subtext="2 critical zones"
        icon={AlertTriangle}
        tone="critical"
      />
    );
    expect(screen.getByText("Active Disasters")).toBeTruthy();
    expect(screen.getByText("4")).toBeTruthy();
    expect(screen.getByText("2 critical zones")).toBeTruthy();
  });

  it("renders ErrorState with retry callback", () => {
    const onRetry = vi.fn();
    render(<ErrorState message="Backend unreachable" onRetry={onRetry} />);
    expect(screen.getByText("Backend unreachable")).toBeTruthy();
    const btn = screen.getByRole("button", { name: /retry/i });
    btn.click();
    expect(onRetry).toHaveBeenCalledTimes(1);
  });
});
