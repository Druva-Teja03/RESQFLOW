"use client";

import React from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, Navigation } from "lucide-react";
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

export default function LogisticsPage() {
  const { hasPermission } = useAuth();
  const queryClient = useQueryClient();

  const { data: deliveries = [], isLoading, error, refetch } = useQuery<any[]>({
    queryKey: ["deliveries"],
    queryFn: () => apiFetch<any[]>("/deliveries"),
  });

  const updateStatus = useMutation({
    mutationFn: ({ id, status }: { id: string; status: string }) =>
      apiFetch(`/deliveries/${id}/status`, {
        method: "PATCH",
        body: JSON.stringify({ status }),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["deliveries"] });
      queryClient.invalidateQueries({ queryKey: ["vehicles"] });
    },
  });

  if (isLoading) return <LoadingSkeleton rows={5} />;
  if (error) return <ErrorState message={(error as Error).message} onRetry={() => refetch()} />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-[#172B4D]">Logistics & Deliveries</h1>
        <p className="text-xs text-[#64748B]">
          Active relief dispatches, route risk status, progress tracking, and delivery confirmation
        </p>
      </div>

      <div className="grid gap-4">
        {deliveries.map((d) => (
          <Card key={d.id} className="p-4">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <div className="flex items-center gap-2">
                  <Navigation className="h-4 w-4 text-[#2563EB]" />
                  <span className="text-sm font-bold text-[#172B4D]">{d.delivery_code}</span>
                  <StatusBadge value={d.status} />
                  <SourceBadge source={d.source_type} />
                  {d.route && <StatusBadge value={d.route.risk_status} />}
                </div>
                <p className="mt-1 text-xs text-[#64748B]">
                  Destination: <strong className="text-[#1E293B]">{d.destination_name}</strong>{" "}
                  • Vehicle: <strong className="text-[#1E293B]">{d.vehicle_reg || "Unassigned"}</strong>
                  {d.route && (
                    <> • Route: {d.route.distance_km} km ({d.route.estimated_duration_min} min) [{d.route.data_source}]</>
                  )}
                </p>
              </div>
              {hasPermission("delivery:write") && d.status !== "DELIVERED" && (
                <Button
                  size="sm"
                  variant="success"
                  onClick={() => updateStatus.mutate({ id: d.id, status: "DELIVERED" })}
                >
                  <CheckCircle2 className="h-3.5 w-3.5" /> Confirm Delivered
                </Button>
              )}
            </div>

            {/* Progress bar */}
            <div className="mt-3">
              <div className="flex justify-between text-[11px] text-[#64748B] mb-1">
                <span>Transit Progress</span>
                <span>{d.progress_pct}%</span>
              </div>
              <div className="h-2 w-full rounded-full bg-slate-100 overflow-hidden">
                <div
                  className="h-full bg-[#2563EB] transition-all"
                  style={{ width: `${d.progress_pct}%` }}
                />
              </div>
            </div>

            {/* Manifest */}
            <div className="mt-3 flex flex-wrap gap-2">
              {d.items?.map((it: any, idx: number) => (
                <span
                  key={idx}
                  className="rounded bg-slate-100 px-2 py-1 text-[11px] text-[#172B4D]"
                >
                  {it.item_name}: <strong>{it.quantity}</strong>
                </span>
              ))}
            </div>
          </Card>
        ))}
      </div>
    </div>
  );
}
