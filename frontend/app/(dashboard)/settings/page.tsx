"use client";

import React from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Server, Shield, Users } from "lucide-react";
import { API_BASE_URL, apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { Card, StatusBadge } from "@/components/ui/primitives";

const ALL_ROLES = [
  "SUPER_ADMIN",
  "DISASTER_ADMIN",
  "OPERATIONS_MANAGER",
  "LOGISTICS_MANAGER",
  "INVENTORY_MANAGER",
  "SUPPLIER",
  "DRIVER",
  "RELIEF_COORDINATOR",
  "VIEWER",
];

export default function SettingsPage() {
  const { hasPermission } = useAuth();
  const queryClient = useQueryClient();

  const { data: health } = useQuery<any>({
    queryKey: ["system-health"],
    queryFn: async () => {
      const res = await fetch(`${API_BASE_URL}/api/health`);
      return res.json();
    },
  });

  const { data: users = [] } = useQuery<any[]>({
    queryKey: ["admin-users"],
    queryFn: () => apiFetch<any[]>("/auth/users"),
    enabled: hasPermission("user:manage"),
  });

  const { data: auditLogs = [] } = useQuery<any[]>({
    queryKey: ["audit-logs"],
    queryFn: () => apiFetch<any[]>("/audit-logs?limit=25"),
    enabled: hasPermission("audit:read"),
  });

  const updateRoleMutation = useMutation({
    mutationFn: ({ userId, role }: { userId: string; role: string }) =>
      apiFetch(`/auth/users/${userId}/role`, {
        method: "PATCH",
        body: JSON.stringify({ role }),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["admin-users"] });
      queryClient.invalidateQueries({ queryKey: ["audit-logs"] });
    },
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-[#172B4D]">System Settings & Governance</h1>
        <p className="text-xs text-[#64748B]">
          Runtime provider status, user role governance, and immutable operational audit logs
        </p>
      </div>

      {health && (
        <Card className="p-4">
          <div className="flex items-center gap-2 text-sm font-semibold text-[#172B4D]">
            <Server className="h-4 w-4 text-[#2563EB]" />
            Backend Service Health
          </div>
          <div className="mt-3 grid gap-3 sm:grid-cols-4 text-xs">
            <div>
              <p className="text-[#64748B]">Service Status</p>
              <div className="mt-1">
                <StatusBadge value={health.status === "healthy" ? "COMPLETED" : "FAILED"} />
              </div>
            </div>
            <div>
              <p className="text-[#64748B]">Database</p>
              <p className="mt-1 font-semibold text-[#172B4D] uppercase">{health.database}</p>
            </div>
            <div>
              <p className="text-[#64748B]">AI Provider</p>
              <p className="mt-1 font-semibold text-[#172B4D]">{health.ai_provider}</p>
            </div>
            <div>
              <p className="text-[#64748B]">Weather Provider</p>
              <p className="mt-1 font-semibold text-[#172B4D]">{health.weather_provider}</p>
            </div>
          </div>
        </Card>
      )}

      {hasPermission("user:manage") && (
        <Card className="p-4">
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-2 text-sm font-semibold text-[#172B4D]">
              <Users className="h-4 w-4 text-[#2563EB]" />
              User & Role Governance (Super Administrator)
            </div>
            <span className="text-[11px] text-[#64748B]">
              Demo admins can manage demo accounts only; production accounts are protected
            </span>
          </div>
          <div className="mt-3 overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-[#E2E8F0] text-[#64748B] uppercase">
                <tr>
                  <th className="py-2">User</th>
                  <th className="py-2">Email</th>
                  <th className="py-2">Account Type</th>
                  <th className="py-2">Role</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E2E8F0]">
                {users.map((u) => (
                  <tr key={u.id}>
                    <td className="py-2 font-semibold text-[#172B4D]">{u.full_name}</td>
                    <td className="py-2 text-[#64748B]">{u.email}</td>
                    <td className="py-2">
                      <StatusBadge value={u.is_demo ? "SIMULATED" : "REAL"} />
                    </td>
                    <td className="py-2">
                      <select
                        value={u.role}
                        disabled={updateRoleMutation.isPending}
                        onChange={(e) =>
                          updateRoleMutation.mutate({ userId: u.id, role: e.target.value })
                        }
                        className="rounded border border-[#E2E8F0] bg-white px-2 py-1 text-xs"
                      >
                        {ALL_ROLES.map((r) => (
                          <option key={r} value={r}>
                            {r === "SUPER_ADMIN" ? "Super Administrator" : r}
                          </option>
                        ))}
                      </select>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      {hasPermission("audit:read") && (
        <Card className="p-4">
          <div className="flex items-center gap-2 text-sm font-semibold text-[#172B4D]">
            <Shield className="h-4 w-4 text-[#0D9488]" />
            Recent Audit Logs
          </div>
          <div className="mt-3 overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-[#E2E8F0] text-[#64748B] uppercase">
                <tr>
                  <th className="py-2">Action</th>
                  <th className="py-2">Entity</th>
                  <th className="py-2">Actor</th>
                  <th className="py-2">Timestamp</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E2E8F0]">
                {auditLogs.map((log) => (
                  <tr key={log.id}>
                    <td className="py-2 font-semibold text-[#172B4D]">{log.action}</td>
                    <td className="py-2">{log.entity_type}</td>
                    <td className="py-2 text-[#64748B]">
                      {log.actor_email || "System"} ({log.actor_role || "SYSTEM"})
                    </td>
                    <td className="py-2 text-[#64748B]">
                      {new Date(log.created_at).toLocaleString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}
    </div>
  );
}
