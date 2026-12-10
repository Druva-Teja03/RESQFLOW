"use client";

import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Building2, Plus } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import {
  Button,
  Card,
  ErrorState,
  LoadingSkeleton,
  StatusBadge,
} from "@/components/ui/primitives";

export default function WarehousesPage() {
  const { hasPermission } = useAuth();
  const queryClient = useQueryClient();
  const [showCreate, setShowCreate] = useState(false);
  const [form, setForm] = useState({
    name: "",
    address: "",
    latitude: 13.0,
    longitude: 77.5,
    contact_person: "",
    contact_phone: "",
    storage_capacity_units: 10000,
  });

  const { data: warehouses = [], isLoading, error, refetch } = useQuery<any[]>({
    queryKey: ["warehouses"],
    queryFn: () => apiFetch<any[]>("/warehouses"),
  });

  const createMutation = useMutation({
    mutationFn: () =>
      apiFetch("/warehouses", { method: "POST", body: JSON.stringify(form) }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["warehouses"] });
      setShowCreate(false);
    },
  });

  if (isLoading) return <LoadingSkeleton rows={4} />;
  if (error) return <ErrorState message={(error as Error).message} onRetry={() => refetch()} />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-[#172B4D]">Warehouses & Relief Depots</h1>
          <p className="text-xs text-[#64748B]">
            Regional storage hubs, capacity utilisation, and depot contacts
          </p>
        </div>
        {hasPermission("warehouse:write") && (
          <Button size="sm" onClick={() => setShowCreate((s) => !s)}>
            <Plus className="h-4 w-4" /> Add Warehouse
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
              placeholder="Warehouse Name"
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
              className="rounded-md border border-[#E2E8F0] px-3 py-2 text-sm"
            />
            <input
              required
              placeholder="Address"
              value={form.address}
              onChange={(e) => setForm({ ...form, address: e.target.value })}
              className="rounded-md border border-[#E2E8F0] px-3 py-2 text-sm"
            />
            <input
              required
              placeholder="Contact Person"
              value={form.contact_person}
              onChange={(e) => setForm({ ...form, contact_person: e.target.value })}
              className="rounded-md border border-[#E2E8F0] px-3 py-2 text-sm"
            />
            <input
              required
              placeholder="Phone"
              value={form.contact_phone}
              onChange={(e) => setForm({ ...form, contact_phone: e.target.value })}
              className="rounded-md border border-[#E2E8F0] px-3 py-2 text-sm"
            />
            <input
              type="number"
              step="0.0001"
              required
              value={form.latitude}
              onChange={(e) => setForm({ ...form, latitude: parseFloat(e.target.value) })}
              className="rounded-md border border-[#E2E8F0] px-3 py-2 text-sm"
            />
            <input
              type="number"
              step="0.0001"
              required
              value={form.longitude}
              onChange={(e) => setForm({ ...form, longitude: parseFloat(e.target.value) })}
              className="rounded-md border border-[#E2E8F0] px-3 py-2 text-sm"
            />
            <div className="md:col-span-3 flex justify-end gap-2">
              <Button type="button" variant="secondary" onClick={() => setShowCreate(false)}>
                Cancel
              </Button>
              <Button type="submit">Save Depot</Button>
            </div>
          </form>
        </Card>
      )}

      <div className="grid gap-4 md:grid-cols-3">
        {warehouses.map((w) => (
          <Card key={w.id} className="p-4 space-y-3">
            <div className="flex items-start justify-between">
              <div className="flex items-center gap-2">
                <Building2 className="h-4 w-4 text-[#2563EB]" />
                <h2 className="text-sm font-semibold text-[#172B4D]">{w.name}</h2>
              </div>
              <StatusBadge value={w.operating_status} />
            </div>
            <p className="text-xs text-[#64748B]">{w.address}</p>
            <div className="grid grid-cols-2 gap-2 rounded-md bg-[#F7F9FC] p-2.5 text-xs">
              <div>
                <p className="text-[#64748B]">Available</p>
                <p className="font-semibold text-[#172B4D]">
                  {w.total_available_units.toLocaleString()}
                </p>
              </div>
              <div>
                <p className="text-[#64748B]">Utilisation</p>
                <p className="font-semibold text-[#172B4D]">{w.utilisation_pct}%</p>
              </div>
            </div>
            <p className="text-[11px] text-[#64748B]">
              Contact: {w.contact_person} ({w.contact_phone})
            </p>
          </Card>
        ))}
      </div>
    </div>
  );
}
