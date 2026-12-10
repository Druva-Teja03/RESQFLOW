"use client";

import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowRightLeft, Plus } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import {
  Button,
  Card,
  ErrorState,
  LoadingSkeleton,
  StatusBadge,
} from "@/components/ui/primitives";

export default function InventoryPage() {
  const { hasPermission } = useAuth();
  const queryClient = useQueryClient();
  const [lowStockOnly, setLowStockOnly] = useState(false);
  const [txForm, setTxForm] = useState({
    warehouse_id: "",
    item_id: "",
    transaction_type: "ADD",
    quantity: 100,
    notes: "",
  });
  const [txError, setTxError] = useState<string | null>(null);

  const { data: inventory = [], isLoading, error, refetch } = useQuery<any[]>({
    queryKey: ["inventory", lowStockOnly],
    queryFn: () => apiFetch<any[]>(`/inventory?low_stock_only=${lowStockOnly}`),
  });
  const { data: warehouses = [] } = useQuery<any[]>({
    queryKey: ["warehouses"],
    queryFn: () => apiFetch<any[]>("/warehouses"),
  });
  const { data: catalog = [] } = useQuery<any[]>({
    queryKey: ["inventory-catalog"],
    queryFn: () => apiFetch<any[]>("/inventory/catalog"),
  });
  const { data: transactions = [] } = useQuery<any[]>({
    queryKey: ["inventory-transactions"],
    queryFn: () => apiFetch<any[]>("/inventory/transactions?limit=15"),
  });

  const txMutation = useMutation({
    mutationFn: () =>
      apiFetch("/inventory/transactions", {
        method: "POST",
        body: JSON.stringify(txForm),
      }),
    onSuccess: () => {
      setTxError(null);
      queryClient.invalidateQueries({ queryKey: ["inventory"] });
      queryClient.invalidateQueries({ queryKey: ["inventory-transactions"] });
      queryClient.invalidateQueries({ queryKey: ["warehouses"] });
    },
    onError: (err: unknown) => {
      setTxError(err instanceof Error ? err.message : "Transaction failed");
    },
  });

  if (isLoading) return <LoadingSkeleton rows={5} />;
  if (error) return <ErrorState message={(error as Error).message} onRetry={() => refetch()} />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-[#172B4D]">Resource Inventory</h1>
          <p className="text-xs text-[#64748B]">
            Auditable warehouse stock levels, reservations, and reorder alerts
          </p>
        </div>
        <label className="flex items-center gap-2 rounded-md border border-[#E2E8F0] bg-white px-3 py-1.5 text-xs font-medium cursor-pointer">
          <input
            type="checkbox"
            checked={lowStockOnly}
            onChange={(e) => setLowStockOnly(e.target.checked)}
          />
          Low Stock Alerts Only
        </label>
      </div>

      {hasPermission("inventory:write") && (
        <Card className="p-4">
          <div className="flex items-center gap-2 text-sm font-semibold text-[#172B4D]">
            <ArrowRightLeft className="h-4 w-4 text-[#2563EB]" />
            Record Inventory Transaction
          </div>
          {txError && (
            <p className="mt-2 text-xs text-[#DC2626] bg-red-50 p-2 rounded">{txError}</p>
          )}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              txMutation.mutate();
            }}
            className="mt-3 grid gap-3 md:grid-cols-5"
          >
            <select
              required
              value={txForm.warehouse_id}
              onChange={(e) => setTxForm({ ...txForm, warehouse_id: e.target.value })}
              className="rounded-md border border-[#E2E8F0] px-2.5 py-1.5 text-xs"
            >
              <option value="">Select Warehouse...</option>
              {warehouses.map((w) => (
                <option key={w.id} value={w.id}>
                  {w.name}
                </option>
              ))}
            </select>
            <select
              required
              value={txForm.item_id}
              onChange={(e) => setTxForm({ ...txForm, item_id: e.target.value })}
              className="rounded-md border border-[#E2E8F0] px-2.5 py-1.5 text-xs"
            >
              <option value="">Select Item...</option>
              {catalog.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name}
                </option>
              ))}
            </select>
            <select
              value={txForm.transaction_type}
              onChange={(e) => setTxForm({ ...txForm, transaction_type: e.target.value })}
              className="rounded-md border border-[#E2E8F0] px-2.5 py-1.5 text-xs"
            >
              <option value="ADD">ADD</option>
              <option value="REMOVE">REMOVE</option>
              <option value="RESERVE">RESERVE</option>
              <option value="RELEASE">RELEASE</option>
              <option value="ADJUST">ADJUST</option>
            </select>
            <input
              type="number"
              min={1}
              required
              value={txForm.quantity}
              onChange={(e) => setTxForm({ ...txForm, quantity: parseFloat(e.target.value) })}
              className="rounded-md border border-[#E2E8F0] px-2.5 py-1.5 text-xs"
            />
            <Button type="submit" size="sm" disabled={txMutation.isPending}>
              <Plus className="h-3.5 w-3.5" />
              Apply
            </Button>
          </form>
        </Card>
      )}

      <Card className="overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-[#E2E8F0] bg-slate-50 text-[#64748B] uppercase">
              <tr>
                <th className="px-4 py-3">Item & SKU</th>
                <th className="px-4 py-3">Category</th>
                <th className="px-4 py-3">Warehouse</th>
                <th className="px-4 py-3">Available</th>
                <th className="px-4 py-3">Reserved</th>
                <th className="px-4 py-3">Threshold</th>
                <th className="px-4 py-3">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E2E8F0]">
              {inventory.map((rec) => (
                <tr key={rec.id} className="hover:bg-slate-50/60">
                  <td className="px-4 py-3">
                    <p className="font-semibold text-[#172B4D]">{rec.item_name}</p>
                    <p className="text-[11px] text-[#64748B]">{rec.sku}</p>
                  </td>
                  <td className="px-4 py-3">{rec.category}</td>
                  <td className="px-4 py-3">{rec.warehouse_name}</td>
                  <td className="px-4 py-3 font-semibold">
                    {rec.available_quantity.toLocaleString()} {rec.unit}
                  </td>
                  <td className="px-4 py-3 text-[#64748B]">
                    {rec.reserved_quantity.toLocaleString()}
                  </td>
                  <td className="px-4 py-3 text-[#64748B]">
                    {rec.reorder_threshold.toLocaleString()}
                  </td>
                  <td className="px-4 py-3">
                    <StatusBadge value={rec.is_low_stock ? "CRITICAL" : "AVAILABLE"} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      <Card className="p-4">
        <h2 className="text-sm font-semibold text-[#172B4D]">Recent Audit Transactions</h2>
        <div className="mt-3 divide-y divide-[#E2E8F0] text-xs">
          {transactions.map((t) => (
            <div key={t.id} className="py-2 flex items-center justify-between">
              <div>
                <StatusBadge value={t.transaction_type} />{" "}
                <span className="ml-2 font-medium text-[#1E293B]">
                  Qty: {t.quantity} (Prev: {t.previous_available} → New: {t.new_available})
                </span>
                {t.notes && <span className="ml-2 text-[#64748B]">— {t.notes}</span>}
              </div>
              <span className="text-[11px] text-[#64748B]">
                {new Date(t.created_at).toLocaleString()}
              </span>
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}
