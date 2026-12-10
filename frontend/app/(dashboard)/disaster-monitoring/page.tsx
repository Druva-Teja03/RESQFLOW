"use client";

import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CloudRain, Plus, Wind } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import {
  Button,
  Card,
  ErrorState,
  LoadingSkeleton,
  SourceBadge,
  StatusBadge,
} from "@/components/ui/primitives";

export default function DisasterMonitoringPage() {
  const { hasPermission } = useAuth();
  const queryClient = useQueryClient();
  const [showCreate, setShowCreate] = useState(false);
  const [form, setForm] = useState({
    name: "",
    category: "FLOOD",
    location_name: "",
    latitude: 12.9716,
    longitude: 77.5946,
    severity: "HIGH",
    affected_radius_km: 15,
    estimated_affected_population: 5000,
    description: "",
  });

  const { data: disasters = [], isLoading, error, refetch } = useQuery<any[]>({
    queryKey: ["disasters"],
    queryFn: () => apiFetch<any[]>("/disasters"),
  });

  const { data: weather } = useQuery<any>({
    queryKey: ["live-weather"],
    queryFn: () =>
      apiFetch<any>(
        "/disasters/weather/live?latitude=12.4244&longitude=75.7382&location_name=Kodagu%2C%20Karnataka"
      ),
  });

  const createMutation = useMutation({
    mutationFn: (payload: typeof form) =>
      apiFetch("/disasters", { method: "POST", body: JSON.stringify(payload) }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["disasters"] });
      setShowCreate(false);
      setForm({
        name: "",
        category: "FLOOD",
        location_name: "",
        latitude: 12.9716,
        longitude: 77.5946,
        severity: "HIGH",
        affected_radius_km: 15,
        estimated_affected_population: 5000,
        description: "",
      });
    },
  });

  const statusMutation = useMutation({
    mutationFn: ({ id, status }: { id: string; status: string }) =>
      apiFetch(`/disasters/${id}`, {
        method: "PATCH",
        body: JSON.stringify({ status }),
      }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["disasters"] }),
  });

  if (isLoading) return <LoadingSkeleton rows={5} />;
  if (error) return <ErrorState message={(error as Error).message} onRetry={() => refetch()} />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-[#172B4D]">Disaster Monitoring</h1>
          <p className="text-xs text-[#64748B]">
            Active incidents, meteorological feeds (Open-Meteo), and impacted zones
          </p>
        </div>
        {hasPermission("disaster:write") && (
          <Button onClick={() => setShowCreate((s) => !s)} size="sm">
            <Plus className="h-4 w-4" />
            Report Disaster
          </Button>
        )}
      </div>

      {/* Weather Integration Card */}
      {weather && (
        <Card className="p-4 border-l-4 border-l-[#0D9488]">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-3">
              <CloudRain className="h-5 w-5 text-[#0D9488]" />
              <div>
                <div className="flex items-center gap-2">
                  <span className="text-sm font-semibold text-[#172B4D]">
                    Meteorological Feed: {weather.location_name}
                  </span>
                  <StatusBadge value={weather.source_status} />
                </div>
                <p className="text-xs text-[#64748B]">
                  {weather.advisory_note} • {weather.attribution}
                </p>
              </div>
            </div>
            <div className="flex items-center gap-5 text-xs">
              <div>
                <span className="text-[#64748B]">Temp:</span>{" "}
                <strong className="text-[#172B4D]">{weather.temperature_c}°C</strong>
              </div>
              <div>
                <span className="text-[#64748B]">Precip:</span>{" "}
                <strong className="text-[#172B4D]">{weather.precipitation_mm} mm</strong>
              </div>
              <div className="flex items-center gap-1">
                <Wind className="h-3.5 w-3.5 text-[#64748B]" />
                <strong className="text-[#172B4D]">{weather.wind_speed_kmh} km/h</strong>
              </div>
            </div>
          </div>
        </Card>
      )}

      {/* Create Form */}
      {showCreate && (
        <Card className="p-5">
          <h2 className="text-sm font-semibold text-[#172B4D]">Register New Disaster Event</h2>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              createMutation.mutate(form);
            }}
            className="mt-4 grid gap-4 md:grid-cols-3"
          >
            <input
              required
              placeholder="Disaster Name"
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
              className="rounded-md border border-[#E2E8F0] px-3 py-2 text-sm"
            />
            <select
              value={form.category}
              onChange={(e) => setForm({ ...form, category: e.target.value })}
              className="rounded-md border border-[#E2E8F0] px-3 py-2 text-sm"
            >
              <option value="FLOOD">Flood</option>
              <option value="CYCLONE">Cyclone</option>
              <option value="HEAVY_RAINFALL">Heavy Rainfall</option>
              <option value="LANDSLIDE">Landslide</option>
              <option value="EARTHQUAKE">Earthquake</option>
              <option value="WILDFIRE">Wildfire</option>
              <option value="EXTREME_HEAT">Extreme Heat</option>
              <option value="INFRASTRUCTURE_DISRUPTION">Infrastructure Disruption</option>
            </select>
            <select
              value={form.severity}
              onChange={(e) => setForm({ ...form, severity: e.target.value })}
              className="rounded-md border border-[#E2E8F0] px-3 py-2 text-sm"
            >
              <option value="LOW">LOW</option>
              <option value="MODERATE">MODERATE</option>
              <option value="HIGH">HIGH</option>
              <option value="CRITICAL">CRITICAL</option>
            </select>
            <input
              required
              placeholder="Location Name"
              value={form.location_name}
              onChange={(e) => setForm({ ...form, location_name: e.target.value })}
              className="rounded-md border border-[#E2E8F0] px-3 py-2 text-sm"
            />
            <input
              type="number"
              step="0.0001"
              required
              placeholder="Latitude"
              value={form.latitude}
              onChange={(e) => setForm({ ...form, latitude: parseFloat(e.target.value) })}
              className="rounded-md border border-[#E2E8F0] px-3 py-2 text-sm"
            />
            <input
              type="number"
              step="0.0001"
              required
              placeholder="Longitude"
              value={form.longitude}
              onChange={(e) => setForm({ ...form, longitude: parseFloat(e.target.value) })}
              className="rounded-md border border-[#E2E8F0] px-3 py-2 text-sm"
            />
            <div className="md:col-span-3 flex justify-end gap-2">
              <Button type="button" variant="secondary" onClick={() => setShowCreate(false)}>
                Cancel
              </Button>
              <Button type="submit" disabled={createMutation.isPending}>
                {createMutation.isPending ? "Saving..." : "Save Disaster"}
              </Button>
            </div>
          </form>
        </Card>
      )}

      {/* Disasters Table */}
      <Card className="overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-[#E2E8F0] bg-slate-50 text-[#64748B] uppercase">
              <tr>
                <th className="px-4 py-3">Code & Name</th>
                <th className="px-4 py-3">Category</th>
                <th className="px-4 py-3">Location</th>
                <th className="px-4 py-3">Severity</th>
                <th className="px-4 py-3">Est. Pop.</th>
                <th className="px-4 py-3">Source</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E2E8F0]">
              {disasters.map((d) => (
                <tr key={d.id} className="hover:bg-slate-50/60">
                  <td className="px-4 py-3">
                    <p className="font-semibold text-[#172B4D]">{d.name}</p>
                    <p className="text-[11px] text-[#64748B]">{d.code}</p>
                  </td>
                  <td className="px-4 py-3">{d.category}</td>
                  <td className="px-4 py-3 text-[#64748B]">{d.location_name}</td>
                  <td className="px-4 py-3">
                    <StatusBadge value={d.severity} />
                  </td>
                  <td className="px-4 py-3">{d.estimated_affected_population.toLocaleString()}</td>
                  <td className="px-4 py-3">
                    <SourceBadge source={d.source_type} />
                  </td>
                  <td className="px-4 py-3">
                    <StatusBadge value={d.status} />
                  </td>
                  <td className="px-4 py-3">
                    {hasPermission("disaster:write") && d.status === "ACTIVE" && (
                      <Button
                        variant="secondary"
                        size="sm"
                        onClick={() => statusMutation.mutate({ id: d.id, status: "RESOLVED" })}
                      >
                        Resolve
                      </Button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}
