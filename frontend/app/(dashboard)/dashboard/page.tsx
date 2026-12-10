"use client";

import React, { useMemo, useState } from "react";
import Link from "next/link";
import dynamic from "next/dynamic";
import { useQuery } from "@tanstack/react-query";
import {
  AlertTriangle,
  Bot,
  Boxes,
  CheckCircle2,
  ClipboardList,
  FlaskConical,
  MapPin,
  PackageCheck,
  Route as RouteIcon,
  ShieldAlert,
  Truck,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiFetch } from "@/lib/api";
import {
  Button,
  Card,
  ErrorState,
  KpiCard,
  LoadingSkeleton,
  SourceBadge,
  StatusBadge,
} from "@/components/ui/primitives";
import type { MapMarker, MapRouteLine } from "@/components/maps/OperationsMap";

const OperationsMap = dynamic(
  () => import("@/components/maps/OperationsMap").then((m) => m.OperationsMap),
  { ssr: false, loading: () => <div className="h-[360px] animate-pulse rounded-lg bg-slate-200" /> }
);

interface DashboardOverview {
  kpis: {
    active_disasters: number;
    affected_locations: number;
    pending_requests: number;
    available_supplies: number;
    active_vehicles: number;
    deliveries_in_progress: number;
    completed_deliveries: number;
    critical_shortages: number;
    pending_approvals: number;
    active_hazards: number;
  };
  severity_distribution: Record<string, number>;
  resource_by_category: { category: string; available_quantity: number }[];
  fleet_status: Record<string, number>;
  recent_requests: Array<{
    id: string;
    request_code: string;
    location_name: string;
    priority: string;
    category: string;
    status: string;
    affected_population: number;
    source_type: string;
    created_at: string;
  }>;
  recent_ai_runs: Array<{
    id: string;
    workflow_name: string;
    status: string;
    provider_used: string;
    source_type: string;
    started_at: string;
  }>;
  alerts: Array<{
    id: string;
    title: string;
    message: string;
    severity: string;
    source_type: string;
    created_at: string;
  }>;
}

export default function DashboardPage() {
  const [includeSimulated, setIncludeSimulated] = useState(true);

  const { data, isLoading, error, refetch } = useQuery<DashboardOverview>({
    queryKey: ["dashboard-overview", includeSimulated],
    queryFn: () =>
      apiFetch<DashboardOverview>(
        `/dashboard/overview?include_simulated=${includeSimulated}`
      ),
  });

  const { data: disasters = [] } = useQuery<any[]>({
    queryKey: ["disasters"],
    queryFn: () => apiFetch<any[]>("/disasters"),
  });
  const { data: warehouses = [] } = useQuery<any[]>({
    queryKey: ["warehouses"],
    queryFn: () => apiFetch<any[]>("/warehouses"),
  });
  const { data: vehicles = [] } = useQuery<any[]>({
    queryKey: ["vehicles"],
    queryFn: () => apiFetch<any[]>("/vehicles"),
  });
  const { data: deliveries = [] } = useQuery<any[]>({
    queryKey: ["deliveries"],
    queryFn: () => apiFetch<any[]>("/deliveries"),
  });
  const { data: hazards = [] } = useQuery<any[]>({
    queryKey: ["route-hazards"],
    queryFn: () => apiFetch<any[]>("/route-hazards"),
  });

  const mapMarkers: MapMarker[] = useMemo(() => {
    const m: MapMarker[] = [];
    disasters.forEach((d) => {
      if (!includeSimulated && d.source_type === "SIMULATED") return;
      m.push({
        id: d.id,
        type: "disaster",
        title: d.name,
        subtitle: `${d.category} • Pop: ${d.estimated_affected_population.toLocaleString()}`,
        lat: d.latitude,
        lon: d.longitude,
        severity: d.severity,
        source_type: d.source_type,
      });
    });
    warehouses.forEach((w) => {
      m.push({
        id: w.id,
        type: "warehouse",
        title: w.name,
        subtitle: `Available: ${w.total_available_units.toLocaleString()} units`,
        lat: w.latitude,
        lon: w.longitude,
        source_type: w.source_type,
      });
    });
    vehicles.forEach((v) => {
      m.push({
        id: v.id,
        type: "vehicle",
        title: `${v.registration_number} (${v.vehicle_type})`,
        subtitle: `${v.availability} • GPS: ${v.gps_source}`,
        lat: v.latitude,
        lon: v.longitude,
        source_type: v.source_type,
      });
    });
    hazards.forEach((h) => {
      m.push({
        id: h.id,
        type: "hazard",
        title: h.title,
        subtitle: h.hazard_type,
        lat: h.latitude,
        lon: h.longitude,
        severity: h.severity,
        source_type: h.source_type,
      });
    });
    return m;
  }, [disasters, warehouses, vehicles, hazards, includeSimulated]);

  const mapRoutes: MapRouteLine[] = useMemo(() => {
    return deliveries
      .filter((d) => d.route?.waypoints?.length >= 2)
      .map((d) => ({
        id: d.id,
        risk_status: d.route.risk_status,
        waypoints: d.route.waypoints,
      }));
  }, [deliveries]);

  if (isLoading) return <LoadingSkeleton rows={6} />;
  if (error || !data) {
    return (
      <ErrorState
        message={error instanceof Error ? error.message : "Failed to load command overview"}
        onRetry={() => refetch()}
      />
    );
  }

  const { kpis } = data;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-[#172B4D]">
            Emergency Operations Command Centre
          </h1>
          <p className="text-xs text-[#64748B]">
            Real-time multi-agent coordination, supply availability, and fleet dispatch overview
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <label className="flex items-center gap-1.5 rounded-md border border-[#E2E8F0] bg-white px-3 py-1.5 text-xs font-medium text-[#1E293B] cursor-pointer">
            <input
              type="checkbox"
              checked={includeSimulated}
              onChange={(e) => setIncludeSimulated(e.target.checked)}
            />
            Include Simulated Data
          </label>
          <Link href="/simulations">
            <Button variant="secondary" size="sm">
              <FlaskConical className="h-3.5 w-3.5" />
              Simulation Workspace
            </Button>
          </Link>
          <Link href="/ai-agents">
            <Button size="sm">
              <Bot className="h-3.5 w-3.5" />
              Run AI Orchestrator
            </Button>
          </Link>
        </div>
      </div>

      {/* 8 Core KPIs */}
      <div className="grid gap-4 grid-cols-2 lg:grid-cols-4">
        <KpiCard
          label="Active Disasters"
          value={kpis.active_disasters}
          subtext={`${kpis.active_hazards} active road hazards`}
          icon={AlertTriangle}
          tone="critical"
        />
        <KpiCard
          label="Affected Locations"
          value={kpis.affected_locations}
          subtext="Villages & relief camps"
          icon={MapPin}
          tone="warning"
        />
        <KpiCard
          label="Pending Requests"
          value={kpis.pending_requests}
          subtext={`${kpis.pending_approvals} AI plans awaiting approval`}
          icon={ClipboardList}
          tone="default"
        />
        <KpiCard
          label="Available Supplies"
          value={kpis.available_supplies.toLocaleString()}
          subtext="Total warehouse stock units"
          icon={Boxes}
          tone="teal"
        />
        <KpiCard
          label="Active Vehicles"
          value={kpis.active_vehicles}
          subtext={`${data.fleet_status.AVAILABLE || 0} available for dispatch`}
          icon={Truck}
          tone="default"
        />
        <KpiCard
          label="Deliveries In Progress"
          value={kpis.deliveries_in_progress}
          subtext={`${data.fleet_status.DELAYED_DELIVERIES || 0} delayed`}
          icon={RouteIcon}
          tone="warning"
        />
        <KpiCard
          label="Completed Deliveries"
          value={kpis.completed_deliveries}
          subtext="Verified arrivals"
          icon={PackageCheck}
          tone="success"
        />
        <KpiCard
          label="Critical Shortages"
          value={kpis.critical_shortages}
          subtext="SKUs below reorder threshold"
          icon={ShieldAlert}
          tone={kpis.critical_shortages > 0 ? "critical" : "success"}
        />
      </div>

      {/* Map + Resource Availability */}
      <div className="grid gap-6 lg:grid-cols-3">
        <div className="lg:col-span-2">
          <OperationsMap markers={mapMarkers} routes={mapRoutes} heightClass="h-[360px]" />
        </div>
        <Card className="p-4 flex flex-col">
          <h2 className="text-sm font-semibold text-[#172B4D]">
            Resource Availability by Category
          </h2>
          <p className="text-xs text-[#64748B]">
            Aggregated across operational warehouses
          </p>
          <div className="mt-4 flex-1 min-h-[260px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={data.resource_by_category}
                layout="vertical"
                margin={{ left: 10, right: 16 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis type="number" tick={{ fontSize: 11, fill: "#64748B" }} />
                <YAxis
                  dataKey="category"
                  type="category"
                  width={110}
                  tick={{ fontSize: 10, fill: "#1E293B" }}
                />
                <Tooltip />
                <Bar dataKey="available_quantity" fill="#2563EB" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>

      {/* Recent Requests, AI Activity & Operational Alerts */}
      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="p-4 lg:col-span-1">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-[#172B4D]">
              Recent Emergency Requests
            </h2>
            <Link href="/emergency-requests" className="text-xs font-medium text-[#2563EB]">
              View all
            </Link>
          </div>
          <div className="mt-3 divide-y divide-[#E2E8F0]">
            {data.recent_requests.map((r) => (
              <div key={r.id} className="py-2.5 flex items-center justify-between gap-2">
                <div className="min-w-0">
                  <p className="text-xs font-semibold text-[#172B4D] truncate">
                    {r.request_code} — {r.location_name}
                  </p>
                  <p className="text-[11px] text-[#64748B]">
                    Pop: {r.affected_population.toLocaleString()}
                  </p>
                </div>
                <div className="flex items-center gap-1 shrink-0">
                  <StatusBadge value={r.priority} />
                  <SourceBadge source={r.source_type} />
                </div>
              </div>
            ))}
          </div>
        </Card>

        <Card className="p-4 lg:col-span-1">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-[#172B4D]">AI Agent Activity</h2>
            <Link href="/ai-agents" className="text-xs font-medium text-[#2563EB]">
              Agent Centre
            </Link>
          </div>
          <div className="mt-3 divide-y divide-[#E2E8F0]">
            {data.recent_ai_runs.length === 0 ? (
              <p className="py-6 text-center text-xs text-[#64748B]">
                No AI workflows executed yet. Launch from AI Agent Centre or Simulations.
              </p>
            ) : (
              data.recent_ai_runs.map((run) => (
                <div key={run.id} className="py-2.5 flex items-center justify-between gap-2">
                  <div>
                    <p className="text-xs font-semibold text-[#172B4D]">
                      {run.workflow_name}
                    </p>
                    <p className="text-[11px] text-[#64748B]">
                      Provider: {run.provider_used}
                    </p>
                  </div>
                  <div className="flex items-center gap-1">
                    <StatusBadge value={run.status} />
                    <SourceBadge source={run.source_type} />
                  </div>
                </div>
              ))
            )}
          </div>
        </Card>

        <Card className="p-4 lg:col-span-1">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-[#172B4D]">Operational Alerts</h2>
            <CheckCircle2 className="h-4 w-4 text-[#0D9488]" />
          </div>
          <div className="mt-3 divide-y divide-[#E2E8F0]">
            {data.alerts.slice(0, 5).map((a) => (
              <div key={a.id} className="py-2.5">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-semibold text-[#172B4D] truncate">
                    {a.title}
                  </span>
                  <SourceBadge source={a.source_type} />
                </div>
                <p className="mt-0.5 text-[11px] text-[#64748B] line-clamp-2">
                  {a.message}
                </p>
              </div>
            ))}
          </div>
        </Card>
      </div>
    </div>
  );
}
