"use client";

import React from "react";
import { useQuery } from "@tanstack/react-query";
import { Shield, Server } from "lucide-react";
import { API_BASE_URL, apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { Card, StatusBadge } from "@/components/ui/primitives";

export default function SettingsPage() {
  const { hasPermission } = useAuth();

  const { data: health } = useQuery<any>({
    queryKey: ["system-health"],
    queryFn: async () => {
      const res = await fetch(`${API_BASE_URL}/api/health`);
      return res.json();
    },
  });

  const { data: auditLogs = [] } = useQuery<any[]>({
    queryKey: ["audit-logs"],
    queryFn: () => apiFetch<any[]>("/audit-logs?limit=25"),
    enabled: hasPermission("audit:read"),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-[#172B4D]">System Settings & Audit Trail</h1>
        <p className="text-xs text-[#64748B]">
          Runtime provider status, security posture, and immutable operational audit logs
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
