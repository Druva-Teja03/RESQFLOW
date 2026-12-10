"use client";

import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Plus, Search } from "lucide-react";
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

export default function EmergencyRequestsPage() {
  const { hasPermission } = useAuth();
  const queryClient = useQueryClient();
  const [search, setSearch] = useState("");
  const [priorityFilter, setPriorityFilter] = useState("");
  const [showCreate, setShowCreate] = useState(false);

  const [form, setForm] = useState({
    location_name: "",
    latitude: 12.9716,
    longitude: 77.5946,
    affected_population: 1200,
    priority: "HIGH",
    category: "WATER_AND_FOOD",
    description: "",
    item_name: "Drinking Water (20L Jerrycan)",
    item_category: "DRINKING_WATER",
    requested_quantity: 500,
  });

  const { data: requests = [], isLoading, error, refetch } = useQuery<any[]>({
    queryKey: ["emergency-requests", search, priorityFilter],
    queryFn: () => {
      const params = new URLSearchParams();
      if (search) params.set("search", search);
      if (priorityFilter) params.set("priority", priorityFilter);
      return apiFetch<any[]>(`/emergency-requests?${params.toString()}`);
    },
  });

  const createMutation = useMutation({
    mutationFn: () =>
      apiFetch("/emergency-requests", {
        method: "POST",
        body: JSON.stringify({
          location_name: form.location_name,
          latitude: form.latitude,
          longitude: form.longitude,
          affected_population: form.affected_population,
          priority: form.priority,
          category: form.category,
          description: form.description,
          items: [
            {
              item_name: form.item_name,
              category: form.item_category,
              unit: "units",
              requested_quantity: form.requested_quantity,
            },
          ],
        }),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["emergency-requests"] });
      setShowCreate(false);
    },
  });

  const statusMutation = useMutation({
    mutationFn: ({ id, status }: { id: string; status: string }) =>
      apiFetch(`/emergency-requests/${id}/status`, {
        method: "PATCH",
        body: JSON.stringify({ status }),
      }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["emergency-requests"] }),
  });

  if (isLoading) return <LoadingSkeleton rows={5} />;
  if (error) return <ErrorState message={(error as Error).message} onRetry={() => refetch()} />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-[#172B4D]">Emergency Requests</h1>
          <p className="text-xs text-[#64748B]">
            Field relief demands, priority triage, and approval status tracking
          </p>
        </div>
        {hasPermission("request:create") && (
          <Button size="sm" onClick={() => setShowCreate((s) => !s)}>
            <Plus className="h-4 w-4" />
            New Request
          </Button>
        )}
      </div>

      {/* Filters */}
      <Card className="p-3 flex flex-wrap items-center gap-3">
        <div className="relative flex-1 min-w-[200px]">
          <Search className="absolute left-2.5 top-2.5 h-3.5 w-3.5 text-[#64748B]" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Filter by location..."
            className="w-full rounded-md border border-[#E2E8F0] pl-8 pr-3 py-1.5 text-xs"
          />
        </div>
        <select
          value={priorityFilter}
          onChange={(e) => setPriorityFilter(e.target.value)}
          className="rounded-md border border-[#E2E8F0] px-3 py-1.5 text-xs"
        >
          <option value="">All Priorities</option>
          <option value="CRITICAL">CRITICAL</option>
          <option value="HIGH">HIGH</option>
          <option value="MEDIUM">MEDIUM</option>
          <option value="LOW">LOW</option>
        </select>
      </Card>

      {showCreate && (
        <Card className="p-5">
          <h2 className="text-sm font-semibold text-[#172B4D]">Submit Emergency Request</h2>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              createMutation.mutate();
            }}
            className="mt-4 grid gap-4 md:grid-cols-3"
          >
            <input
              required
              placeholder="Location / Camp Name"
              value={form.location_name}
              onChange={(e) => setForm({ ...form, location_name: e.target.value })}
              className="rounded-md border border-[#E2E8F0] px-3 py-2 text-sm"
            />
            <select
              value={form.priority}
              onChange={(e) => setForm({ ...form, priority: e.target.value })}
              className="rounded-md border border-[#E2E8F0] px-3 py-2 text-sm"
            >
              <option value="CRITICAL">CRITICAL</option>
              <option value="HIGH">HIGH</option>
              <option value="MEDIUM">MEDIUM</option>
              <option value="LOW">LOW</option>
            </select>
            <input
              type="number"
              min={1}
              required
              placeholder="Affected Population"
              value={form.affected_population}
              onChange={(e) => setForm({ ...form, affected_population: parseInt(e.target.value, 10) })}
              className="rounded-md border border-[#E2E8F0] px-3 py-2 text-sm"
            />
            <input
              required
              placeholder="Requested Item Name"
              value={form.item_name}
              onChange={(e) => setForm({ ...form, item_name: e.target.value })}
              className="rounded-md border border-[#E2E8F0] px-3 py-2 text-sm"
            />
            <input
              type="number"
              min={1}
              required
              placeholder="Quantity"
              value={form.requested_quantity}
              onChange={(e) => setForm({ ...form, requested_quantity: parseFloat(e.target.value) })}
              className="rounded-md border border-[#E2E8F0] px-3 py-2 text-sm"
            />
            <div className="flex justify-end gap-2 items-center">
              <Button type="button" variant="secondary" onClick={() => setShowCreate(false)}>
                Cancel
              </Button>
              <Button type="submit" disabled={createMutation.isPending}>
                Submit Request
              </Button>
            </div>
          </form>
        </Card>
      )}

      <Card className="overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-[#E2E8F0] bg-slate-50 text-[#64748B] uppercase">
              <tr>
                <th className="px-4 py-3">Request</th>
                <th className="px-4 py-3">Location</th>
                <th className="px-4 py-3">Requested Supplies</th>
                <th className="px-4 py-3">Priority</th>
                <th className="px-4 py-3">Source</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E2E8F0]">
              {requests.map((r) => (
                <tr key={r.id} className="hover:bg-slate-50/60">
                  <td className="px-4 py-3">
                    <p className="font-semibold text-[#172B4D]">{r.request_code}</p>
                    <p className="text-[11px] text-[#64748B]">
                      Pop: {r.affected_population.toLocaleString()}
                    </p>
                  </td>
                  <td className="px-4 py-3">{r.location_name}</td>
                  <td className="px-4 py-3">
                    {r.items?.map((it: any) => (
                      <div key={it.id} className="text-[11px]">
                        {it.item_name}: <strong>{it.requested_quantity}</strong> {it.unit}
                      </div>
                    ))}
                  </td>
                  <td className="px-4 py-3">
                    <StatusBadge value={r.priority} />
                  </td>
                  <td className="px-4 py-3">
                    <SourceBadge source={r.source_type} />
                  </td>
                  <td className="px-4 py-3">
                    <StatusBadge value={r.status} />
                  </td>
                  <td className="px-4 py-3">
                    {hasPermission("request:approve") && r.status === "SUBMITTED" && (
                      <div className="flex gap-1.5">
                        <Button
                          size="sm"
                          variant="success"
                          onClick={() => statusMutation.mutate({ id: r.id, status: "APPROVED" })}
                        >
                          Approve
                        </Button>
                        <Button
                          size="sm"
                          variant="danger"
                          onClick={() => statusMutation.mutate({ id: r.id, status: "REJECTED" })}
                        >
                          Reject
                        </Button>
                      </div>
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
