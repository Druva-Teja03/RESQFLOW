"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { ShieldCheck, KeyRound, AlertCircle } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { Button, Card } from "@/components/ui/primitives";

interface DemoAccount {
  email: string;
  full_name: string;
  role: string;
}

export default function LoginPage() {
  const { login } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const { data: demoAccounts = [] } = useQuery<DemoAccount[]>({
    queryKey: ["demo-accounts"],
    queryFn: () => apiFetch<DemoAccount[]>("/auth/demo-accounts"),
  });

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

  const handleDemoLogin = async (demoEmail: string) => {
    setError(null);
    setEmail(demoEmail);
    setPassword("ResQFlow2026!");
    setSubmitting(true);
    try {
      await login(demoEmail, "ResQFlow2026!");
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

        <Card className="p-6 md:p-8 bg-slate-50/60">
          <div className="flex items-center gap-2">
            <KeyRound className="h-4 w-4 text-[#2563EB]" />
            <h2 className="text-sm font-semibold text-[#172B4D]">
              Hackathon Judge Demo Access
            </h2>
          </div>
          <p className="mt-1 text-xs text-[#64748B]">
            Select any operational role below to test role-based access control and
            collaborative multi-agent workflows.
          </p>
          <div className="mt-4 space-y-2 max-h-80 overflow-y-auto">
            {demoAccounts.map((acc) => (
              <button
                key={acc.email}
                type="button"
                disabled={submitting}
                onClick={() => handleDemoLogin(acc.email)}
                className="flex w-full items-center justify-between rounded-md border border-[#E2E8F0] bg-white px-3 py-2.5 text-left hover:border-[#2563EB] hover:bg-blue-50/30 transition-colors cursor-pointer"
              >
                <div>
                  <p className="text-xs font-semibold text-[#172B4D]">{acc.full_name}</p>
                  <p className="text-[11px] text-[#64748B]">{acc.email}</p>
                </div>
                <span className="rounded bg-slate-100 px-2 py-0.5 text-[10px] font-semibold text-[#172B4D]">
                  {acc.role.replaceAll("_", " ")}
                </span>
              </button>
            ))}
          </div>
        </Card>
      </div>
    </div>
  );
}
