import React from "react";
import { describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import LoginPage from "@/app/(auth)/login/page";

const mockLogin = vi.fn().mockResolvedValue(undefined);

vi.mock("@/lib/auth-context", () => ({
  useAuth: () => ({
    user: null,
    loading: false,
    login: mockLogin,
    register: vi.fn(),
    logout: vi.fn(),
    hasPermission: () => false,
  }),
}));

vi.mock("@/lib/api", async () => {
  const actual = await vi.importActual<typeof import("@/lib/api")>("@/lib/api");
  return {
    ...actual,
    apiFetch: vi.fn().mockResolvedValue([
      { email: "superadmin.demo@resqflow.org", full_name: "Hackathon Super Admin (Demo)", role: "SUPER_ADMIN", is_demo: true },
      { email: "ops.manager@resqflow.org", full_name: "Aarav Sharma", role: "OPERATIONS_MANAGER", is_demo: true },
      { email: "disaster.admin@resqflow.org", full_name: "Ananya Deshmukh", role: "DISASTER_ADMIN", is_demo: true },
      { email: "logistics@resqflow.org", full_name: "Priya Nair", role: "LOGISTICS_MANAGER", is_demo: true },
      { email: "inventory@resqflow.org", full_name: "Vikram Rao", role: "INVENTORY_MANAGER", is_demo: true },
      { email: "coordinator@resqflow.org", full_name: "Meera Kulkarni", role: "RELIEF_COORDINATOR", is_demo: true },
      { email: "supplier@resqflow.org", full_name: "Karthik Hegde", role: "SUPPLIER", is_demo: true },
      { email: "driver@resqflow.org", full_name: "Ramesh Gowda", role: "DRIVER", is_demo: true },
      { email: "viewer@resqflow.org", full_name: "Judge Demo Viewer", role: "VIEWER", is_demo: true },
    ]),
  };
});

describe("LoginPage Hackathon Judge Demo Access", () => {
  it("renders all 9 demo accounts including Super Administrator, populates credentials, and triggers one-click login", async () => {
    const qc = new QueryClient();
    render(
      <QueryClientProvider client={qc}>
        <LoginPage />
      </QueryClientProvider>
    );

    await waitFor(() => {
      expect(screen.getByText("Hackathon Super Admin (Demo)")).toBeTruthy();
      expect(screen.getAllByText(/Super Administrator/).length).toBeGreaterThan(0);
      expect(screen.getByText("Judge Demo Viewer")).toBeTruthy();
    });

    const signInButtons = screen.getAllByRole("button", { name: /^demo sign in$/i });
    expect(signInButtons.length).toBe(9);

    // Clicking the Super Admin account row populates email & password
    fireEvent.click(screen.getByText("Hackathon Super Admin (Demo)"));
    const emailInput = screen.getByPlaceholderText("ops.manager@resqflow.org") as HTMLInputElement;
    expect(emailInput.value).toBe("superadmin.demo@resqflow.org");

    // Clicking Demo Sign In calls login with Super Admin demo credentials
    fireEvent.click(signInButtons[0]);
    await waitFor(() => {
      expect(mockLogin).toHaveBeenCalledWith("superadmin.demo@resqflow.org", "ResQFlow2026!");
    });
  });
});
