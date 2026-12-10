"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import {
  AlertCircle,
  CheckCircle2,
  KeyRound,
  LogIn,
  RefreshCw,
  ShieldCheck,
} from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { Button, Card } from "@/components/ui/primitives";

interface DemoAccount {
  email: string;
  full_name: string;
  role: string;
}

const FALLBACK_DEMO_ACCOUNTS: DemoAccount[] = [
  { email: "superadmin.demo@resqflow.org", full_name: "Hackathon Super Admin (Demo)", role: "SUPER_ADMIN" },
  { email: "ops.manager@resqflow.org", full_name: "Aarav Sharma", role: "OPERATIONS_MANAGER" },
  { email: "disaster.admin@resqflow.org", full_name: "Ananya Deshmukh", role: "DISASTER_ADMIN" },
  { email: "logistics@resqflow.org", full_name: "Priya Nair", role: "LOGISTICS_MANAGER" },
  { email: "inventory@resqflow.org", full_name: "Vikram Rao", role: "INVENTORY_MANAGER" },
  { email: "coordinator@resqflow.org", full_name: "Meera Kulkarni", role: "RELIEF_COORDINATOR" },
  { email: "supplier@resqflow.org", full_name: "Karthik Hegde", role: "SUPPLIER" },
  { email: "driver@resqflow.org", full_name: "Ramesh Gowda", role: "DRIVER" },
  { email: "viewer@resqflow.org", full_name: "Judge Demo Viewer", role: "VIEWER" },
];

function formatRoleLabel(role: string): string {
  if (role === "SUPER_ADMIN") return "Super Administrator";
  return role.replaceAll("_", " ");
}

export default function LoginPage() {
  const { login } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [selectedEmail, setSelectedEmail] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const {
    data: fetchedAccounts,
    isLoading: demoLoading,
    isError: demoError,
    error: demoQueryError,
    refetch: refetchDemoAccounts,
  } = useQuery<DemoAccount[]>({
    queryKey: ["demo-accounts"],
    queryFn: () => apiFetch<DemoAccount[]>("/auth/demo-accounts"),
    retry: 1,
  });

  const demoAccounts =
    fetchedAccounts && fetchedAccounts.length > 0
      ? fetchedAccounts
      : demoError
        ? FALLBACK_DEMO_ACCOUNTS
        : [];

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await login(email, password);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Authentication failed");
    } finally {
      setSubmitting(false);
    }
  };

  const handleSelectDemo = (acc: DemoAccount) => {
    setSelectedEmail(acc.email);
    setEmail(acc.email);
    setPassword("ResQFlow2026!");
    setError(null);
  };

  const handleOneClickDemoLogin = async (acc: DemoAccount) => {
    handleSelectDemo(acc);
    setSubmitting(true);
    try {
      await login(acc.email, "ResQFlow2026!");
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Demo login failed");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-[#F7F9FC] p-4">
      <div className="w-full max-w-4xl grid gap-6 md:grid-cols-2">
        <Card className="p-6 md:p-8">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-md bg-[#172B4D] text-white">
              <ShieldCheck className="h-5 w-5" />
            </div>
            <div>
              <h1 className="text-lg font-bold text-[#172B4D]">RESQFLOW</h1>
              <p className="text-xs text-[#64748B]">
                Emergency Operations & Supply Chain Command
              </p>
            </div>
          </div>

          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            {error && (
              <div className="flex items-center gap-2 rounded-md border border-red-200 bg-red-50 p-3 text-xs text-[#DC2626]">
                <AlertCircle className="h-4 w-4 shrink-0" />
                <span>{error}</span>
              </div>
            )}
            <div>
              <label className="block text-xs font-medium text-[#1E293B]">
                Work Email
              </label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="ops.manager@resqflow.org"
                className="mt-1 w-full rounded-md border border-[#E2E8F0] px-3 py-2 text-sm focus:border-[#2563EB] focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-[#1E293B]">
                Password
              </label>
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Enter password"
                className="mt-1 w-full rounded-md border border-[#E2E8F0] px-3 py-2 text-sm focus:border-[#2563EB] focus:outline-none"
              />
            </div>
            <Button type="submit" disabled={submitting} className="w-full">
              {submitting ? "Signing in..." : "Sign In to Command Centre"}
            </Button>
          </form>

          <p className="mt-5 text-center text-xs text-[#64748B]">
            New field coordinator?{" "}
            <Link href="/register" className="font-medium text-[#2563EB] hover:underline">
              Register account
            </Link>
          </p>
        </Card>

        <Card className="p-6 md:p-8 bg-slate-50/60 flex flex-col">
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <KeyRound className="h-4 w-4 text-[#2563EB]" />
              <h2 className="text-sm font-semibold text-[#172B4D]">
                Hackathon Judge Demo Access
              </h2>
            </div>
            <span className="rounded bg-blue-50 px-2 py-0.5 text-[10px] font-semibold text-[#2563EB]">
              {demoAccounts.length || 9} Demo Roles
            </span>
          </div>
          <p className="mt-1 text-xs text-[#64748B]">
            Click a role to populate credentials, or use <strong>Demo Sign In</strong> for
            one-click access. Includes a dedicated <strong>HACKATHON DEMO</strong> Super Administrator account.
          </p>

          {demoError && (
            <div className="mt-3 flex items-center justify-between gap-2 rounded-md border border-amber-200 bg-amber-50 p-2.5 text-[11px] text-[#D97706]">
              <span>
                Backend unreachable ({demoQueryError instanceof Error ? demoQueryError.message : "offline"}). Showing cached demo roles.
              </span>
              <button
                type="button"
                onClick={() => refetchDemoAccounts()}
                className="inline-flex items-center gap-1 font-semibold underline cursor-pointer shrink-0"
              >
                <RefreshCw className="h-3 w-3" /> Retry
              </button>
            </div>
          )}

          <div className="mt-4 space-y-2 max-h-80 overflow-y-auto pr-1">
            {demoLoading ? (
              Array.from({ length: 5 }).map((_, idx) => (
                <div
                  key={idx}
                  className="h-12 w-full animate-pulse rounded-md bg-slate-200/70"
                />
              ))
            ) : (
              demoAccounts.map((acc) => {
                const isSelected = selectedEmail === acc.email;
                return (
                  <div
                    key={acc.email}
                    onClick={() => handleSelectDemo(acc)}
                    role="button"
                    tabIndex={0}
                    onKeyDown={(e) => {
                      if (e.key === "Enter" || e.key === " ") {
                        e.preventDefault();
                        handleSelectDemo(acc);
                      }
                    }}
                    className={`flex items-center justify-between gap-2 rounded-md border px-3 py-2 text-left transition-colors cursor-pointer ${
                      isSelected
                        ? "border-[#2563EB] bg-blue-50/50"
                        : "border-[#E2E8F0] bg-white hover:border-[#3B82F6]"
                    }`}
                  >
                    <div className="min-w-0">
                      <div className="flex items-center gap-1.5">
                        {isSelected && (
                          <CheckCircle2 className="h-3.5 w-3.5 text-[#2563EB] shrink-0" />
                        )}
                        <p className="text-xs font-semibold text-[#172B4D] truncate">
                          {acc.full_name}
                        </p>
                        {acc.role === "SUPER_ADMIN" && (
                          <span className="rounded bg-amber-50 border border-amber-200 px-1.5 py-0.5 text-[9px] font-semibold text-[#D97706] shrink-0">
                            HACKATHON DEMO
                          </span>
                        )}
                      </div>
                      <p className="text-[11px] text-[#64748B] truncate">
                        {acc.email} •{" "}
                        <span className="font-medium text-[#1E293B]">
                          {formatRoleLabel(acc.role)}
                        </span>
                      </p>
                    </div>
                    <Button
                      type="button"
                      size="sm"
                      variant="secondary"
                      disabled={submitting}
                      onClick={(e) => {
                        e.stopPropagation();
                        handleOneClickDemoLogin(acc);
                      }}
                      className="shrink-0"
                    >
                      <LogIn className="h-3 w-3" />
                      Demo Sign In
                    </Button>
                  </div>
                );
              })
            )}
          </div>
        </Card>
      </div>
    </div>
  );
}
