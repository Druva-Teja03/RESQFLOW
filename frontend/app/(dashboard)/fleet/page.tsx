"use client";

import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Plus, Truck } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import {
  Button,
  Card,
  ErrorState,
  LoadingSkeleton,
  StatusBadge,
} from "@/components/ui/primitives";

export default function FleetPage() {
  const { hasPermission } = useAuth();
  const queryClient = useQueryClient();
  const [showCreate, setShowCreate] = useState(false);
  const [form, setForm] = useState({
    registration_number: "",
    vehicle_type: "MINI_TRUCK",
    capacity_units: 1000,
    current_location_name: "Bengaluru Central Relief Depot",
    latitude: 13.0285,
    longitude: 77.5197,
  });

  const { data: vehicles = [], isLoading, error, refetch } = useQuery<any[]>({
    queryKey: ["vehicles"],
    queryFn: () => apiFetch<any[]>("/vehicles"),
  });

  const createMutation = useMutation({
    mutationFn: () =>
      apiFetch("/vehicles", { method: "POST", body: JSON.stringify(form) }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["vehicles"] });
      setShowCreate(false);
    },
  });

  if (isLoading) return <LoadingSkeleton rows={5} />;
  if (error) return <ErrorState message={(error as Error).message} onRetry={() => refetch()} />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-[#172B4D]">Fleet & Vehicle Management</h1>
          <p className="text-xs text-[#64748B]">
            Vehicle readiness, driver assignments, capacity, and GPS source classification
          </p>
        </div>
        {hasPermission("fleet:write") && (
          <Button size="sm" onClick={() => setShowCreate((s) => !s)}>
            <Plus className="h-4 w-4" /> Register Vehicle
          </Button>
        )}
      </div>

      {showCreate && (
        <Card className="p-5">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              createMutation.mutate();
            }}
            className="grid gap-3 md:grid-cols-3"
          >
            <input
              required
              placeholder="Registration (e.g. KA-01-G-9988)"
              value={form.registration_number}
              onChange={(e) => setForm({ ...form, registration_number: e.target.value })}
              className="rounded-md border border-[#E2E8F0] px-3 py-2 text-sm"
            />
            <select
              value={form.vehicle_type}
              onChange={(e) => setForm({ ...form, vehicle_type: e.target.value })}
              className="rounded-md border border-[#E2E8F0] px-3 py-2 text-sm"
            >
              <option value="MINI_TRUCK">MINI_TRUCK</option>
              <option value="HEAVY_TRUCK">HEAVY_TRUCK</option>
              <option value="WATER_TANKER">WATER_TANKER</option>
              <option value="AMBULANCE">AMBULANCE</option>
              <option value="RESCUE_VEHICLE">RESCUE_VEHICLE</option>
              <option value="UTILITY_VEHICLE">UTILITY_VEHICLE</option>
            </select>
            <input
              type="number"
              min={50}
              required
              placeholder="Capacity Units"
              value={form.capacity_units}
              onChange={(e) => setForm({ ...form, capacity_units: parseFloat(e.target.value) })}
              className="rounded-md border border-[#E2E8F0] px-3 py-2 text-sm"
            />
            <input
              required
              placeholder="Current Location"
              value={form.current_location_name}
              onChange={(e) => setForm({ ...form, current_location_name: e.target.value })}
              className="rounded-md border border-[#E2E8F0] px-3 py-2 text-sm"
            />
            <div className="md:col-span-2 flex justify-end gap-2 items-center">
              <Button type="button" variant="secondary" onClick={() => setShowCreate(false)}>
                Cancel
              </Button>
              <Button type="submit">Save Vehicle</Button>
            </div>
          </form>
        </Card>
      )}

      <Card className="overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-[#E2E8F0] bg-slate-50 text-[#64748B] uppercase">
              <tr>
                <th className="px-4 py-3">Vehicle</th>
                <th className="px-4 py-3">Driver</th>
                <th className="px-4 py-3">Capacity</th>
                <th className="px-4 py-3">Current Location</th>
                <th className="px-4 py-3">GPS Source</th>
                <th className="px-4 py-3">Availability</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E2E8F0]">
              {vehicles.map((v) => (
                <tr key={v.id} className="hover:bg-slate-50/60">
                  <td className="px-4 py-3">
                    <div className="flex items-center gap-2">
                      <Truck className="h-4 w-4 text-[#0D9488]" />
                      <div>
                        <p className="font-semibold text-[#172B4D]">{v.registration_number}</p>
                        <p className="text-[11px] text-[#64748B]">{v.vehicle_type}</p>
                      </div>
                    </div>
                  </td>
                  <td className="px-4 py-3">{v.driver_name}</td>
                  <td className="px-4 py-3">{v.capacity_units.toLocaleString()} units</td>
                  <td className="px-4 py-3 text-[#64748B]">
                    {v.current_location_name}
                    <div className="text-[10px]">
                      {v.latitude.toFixed(4)}, {v.longitude.toFixed(4)}
                    </div>
                  </td>
                  <td className="px-4 py-3">
                    <StatusBadge value={v.gps_source} />
                  </td>
                  <td className="px-4 py-3">
                    <StatusBadge value={v.availability} />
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
