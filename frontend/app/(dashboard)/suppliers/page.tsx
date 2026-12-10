"use client";

import React from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import {
  Button,
  Card,
  ErrorState,
  LoadingSkeleton,
  StatusBadge,
} from "@/components/ui/primitives";

export default function SuppliersPage() {
  const { hasPermission } = useAuth();
  const queryClient = useQueryClient();

  const { data: suppliers = [], isLoading, error, refetch } = useQuery<any[]>({
    queryKey: ["suppliers"],
    queryFn: () => apiFetch<any[]>("/suppliers"),
  });

  const { data: orders = [] } = useQuery<any[]>({
    queryKey: ["supplier-orders"],
    queryFn: () => apiFetch<any[]>("/suppliers/orders"),
  });

  const confirmOrder = useMutation({
    mutationFn: (id: string) =>
      apiFetch(`/suppliers/orders/${id}/confirm`, { method: "POST" }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["supplier-orders"] }),
  });

  if (isLoading) return <LoadingSkeleton rows={4} />;
  if (error) return <ErrorState message={(error as Error).message} onRetry={() => refetch()} />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-[#172B4D]">Suppliers & Relief Partners</h1>
        <p className="text-xs text-[#64748B]">
          Verified NGOs, government depots, and private vendors with proposed replenishment orders
        </p>
      </div>

      <div className="grid gap-4 md:grid-cols-3">
        {suppliers.map((s) => (
          <Card key={s.id} className="p-4 space-y-2.5">
            <div className="flex items-start justify-between gap-2">
              <div>
                <h2 className="text-sm font-semibold text-[#172B4D]">{s.name}</h2>
                <p className="text-[11px] text-[#64748B]">{s.organisation_type} • {s.location_name}</p>
              </div>
              <StatusBadge value={s.verification_status} />
            </div>
            <p className="text-xs text-[#64748B]">
              {s.contact_person} • {s.phone}
            </p>
            <div className="border-t border-[#E2E8F0] pt-2 space-y-1">
              <p className="text-[11px] font-semibold text-[#172B4D]">Available Stock:</p>
              {s.inventory?.map((inv: any) => (
                <div key={inv.item_id} className="flex justify-between text-xs">
                  <span className="text-[#64748B]">{inv.item_name}</span>
                  <span className="font-medium text-[#172B4D]">
                    {inv.available_quantity.toLocaleString()} ({inv.lead_time_hours}h)
                  </span>
                </div>
              ))}
            </div>
          </Card>
        ))}
      </div>

      <Card className="p-4">
        <h2 className="text-sm font-semibold text-[#172B4D]">
          Supplier Orders (Proposed orders require authorised confirmation)
        </h2>
        <div className="mt-3 overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-[#E2E8F0] text-[#64748B] uppercase">
              <tr>
                <th className="py-2">Order Code</th>
                <th className="py-2">Supplier</th>
                <th className="py-2">Item</th>
                <th className="py-2">Quantity</th>
                <th className="py-2">Status</th>
                <th className="py-2">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E2E8F0]">
              {orders.map((o) => (
                <tr key={o.id}>
                  <td className="py-2.5 font-semibold text-[#172B4D]">{o.order_code}</td>
                  <td className="py-2.5">{o.supplier_name}</td>
                  <td className="py-2.5">{o.item_name}</td>
                  <td className="py-2.5">{o.quantity}</td>
                  <td className="py-2.5">
                    <StatusBadge value={o.status} />
                  </td>
                  <td className="py-2.5">
                    {hasPermission("approval:decide") && o.status === "PROPOSED" && (
                      <Button
                        size="sm"
                        variant="success"
                        onClick={() => confirmOrder.mutate(o.id)}
                      >
                        Confirm Order
                      </Button>
                    )}
                  </td>
                </tr>
              ))}
              {orders.length === 0 && (
                <tr>
                  <td colSpan={6} className="py-4 text-center text-[#64748B]">
                    No supplier orders yet.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}
