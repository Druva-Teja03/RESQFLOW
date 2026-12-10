"use client";

import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Download, Printer } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { API_BASE_URL, apiFetch, getStoredAccessToken } from "@/lib/api";
import {
  Button,
  Card,
  ErrorState,
  KpiCard,
  LoadingSkeleton,
} from "@/components/ui/primitives";
import { Bot, CheckCircle2, PackageCheck, Truck } from "lucide-react";

export default function AnalyticsPage() {
  const [includeSimulated, setIncludeSimulated] = useState(true);

  const { data, isLoading, error, refetch } = useQuery<any>({
    queryKey: ["analytics-overview", includeSimulated],
    queryFn: () =>
      apiFetch<any>(`/analytics/overview?include_simulated=${includeSimulated}`),
  });

  const handleExportCsv = async () => {
    const token = getStoredAccessToken();
    const res = await fetch(`${API_BASE_URL}/api/v1/analytics/export/csv`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!res.ok) return;
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "resqflow_allocations_report.csv";
    a.click();
    URL.revokeObjectURL(url);
  };

  if (isLoading) return <LoadingSkeleton rows={6} />;
  if (error || !data) {
    return (
      <ErrorState
        message={error instanceof Error ? error.message : "Failed to load analytics"}
        onRetry={() => refetch()}
      />
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-[#172B4D]">Analytics & Operational Reports</h1>
          <p className="text-xs text-[#64748B]">
            Metrics computed directly from persisted database records
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2 no-print">
          <label className="flex items-center gap-1.5 rounded-md border border-[#E2E8F0] bg-white px-3 py-1.5 text-xs font-medium cursor-pointer">
            <input
              type="checkbox"
              checked={includeSimulated}
              onChange={(e) => setIncludeSimulated(e.target.checked)}
            />
            Include Simulated Records
          </label>
          <Button variant="secondary" size="sm" onClick={handleExportCsv}>
            <Download className="h-3.5 w-3.5" /> Export CSV
          </Button>
          <Button variant="secondary" size="sm" onClick={() => window.print()}>
            <Printer className="h-3.5 w-3.5" /> Print Report
          </Button>
        </div>
      </div>

      <div className="grid gap-4 grid-cols-2 lg:grid-cols-4">
        <KpiCard
          label="Total Deliveries"
          value={data.delivery_metrics.total}
          icon={Truck}
          tone="default"
        />
        <KpiCard
          label="Completion Rate"
          value={`${data.delivery_metrics.completion_rate_pct}%`}
          icon={PackageCheck}
          tone="success"
        />
        <KpiCard
          label="Agent Runs"
          value={data.agent_metrics.total_runs}
          icon={Bot}
          tone="teal"
        />
        <KpiCard
          label="Agent Success Rate"
          value={`${data.agent_metrics.success_rate_pct}%`}
          icon={CheckCircle2}
          tone="success"
        />
      </div>

      <div className="grid gap-6 md:grid-cols-2">
        <Card className="p-4">
          <h2 className="text-sm font-semibold text-[#172B4D]">Disasters by Category</h2>
          <div className="mt-4 h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.disasters_by_category}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="category" tick={{ fontSize: 11 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="count" fill="#2563EB" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card className="p-4">
          <h2 className="text-sm font-semibold text-[#172B4D]">Warehouse Utilisation (%)</h2>
          <div className="mt-4 h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.warehouse_utilisation}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="warehouse" tick={{ fontSize: 10 }} />
                <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="utilisation_pct" fill="#0D9488" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>
    </div>
  );
}
