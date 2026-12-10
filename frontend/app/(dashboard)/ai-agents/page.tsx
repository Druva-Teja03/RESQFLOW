"use client";

import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Bot, CheckCircle2, Play, ShieldCheck, XCircle } from "lucide-react";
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

export default function AIAgentsPage() {
  const { hasPermission } = useAuth();
  const queryClient = useQueryClient();
  const [selectedRunId, setSelectedRunId] = useState<string | null>(null);
  const [selectedDisasterId, setSelectedDisasterId] = useState<string>("");

  const { data: runs = [], isLoading, error, refetch } = useQuery<any[]>({
    queryKey: ["ai-workflows"],
    queryFn: () => apiFetch<any[]>("/ai/workflows"),
  });

  const { data: approvals = [] } = useQuery<any[]>({
    queryKey: ["approvals"],
    queryFn: () => apiFetch<any[]>("/approvals"),
  });

  const { data: disasters = [] } = useQuery<any[]>({
    queryKey: ["disasters"],
    queryFn: () => apiFetch<any[]>("/disasters"),
  });

  const activeRunId = selectedRunId || runs[0]?.id || null;
  const { data: runDetail } = useQuery<any>({
    queryKey: ["ai-workflow-detail", activeRunId],
    queryFn: () => apiFetch<any>(`/ai/workflows/${activeRunId}`),
    enabled: !!activeRunId,
  });

  const triggerMutation = useMutation({
    mutationFn: () =>
      apiFetch<any>("/ai/workflows/relief-response", {
        method: "POST",
        body: JSON.stringify({
          disaster_id: selectedDisasterId || null,
        }),
      }),
    onSuccess: (res) => {
      setSelectedRunId(res.run_id);
      queryClient.invalidateQueries({ queryKey: ["ai-workflows"] });
      queryClient.invalidateQueries({ queryKey: ["approvals"] });
    },
  });

  const approveMutation = useMutation({
    mutationFn: (approvalId: string) =>
      apiFetch(`/approvals/${approvalId}/approve`, {
        method: "POST",
        body: JSON.stringify({ decision_notes: "Approved via AI Agent Command Centre" }),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["approvals"] });
      queryClient.invalidateQueries({ queryKey: ["ai-workflows"] });
      queryClient.invalidateQueries({ queryKey: ["ai-workflow-detail"] });
      queryClient.invalidateQueries({ queryKey: ["deliveries"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-overview"] });
    },
  });

  const rejectMutation = useMutation({
    mutationFn: (approvalId: string) =>
      apiFetch(`/approvals/${approvalId}/reject`, {
        method: "POST",
        body: JSON.stringify({ decision_notes: "Rejected by human operator" }),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["approvals"] });
      queryClient.invalidateQueries({ queryKey: ["ai-workflows"] });
    },
  });

  if (isLoading) return <LoadingSkeleton rows={5} />;
  if (error) return <ErrorState message={(error as Error).message} onRetry={() => refetch()} />;

  const pendingApprovals = approvals.filter((a) => a.status === "PENDING");

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-[#172B4D]">
            Multi-Agent AI Orchestration Centre
          </h1>
          <p className="text-xs text-[#64748B]">
            9 collaborative LangGraph agents transforming disaster signals into human-approved relief plans
          </p>
        </div>
        {hasPermission("ai:workflow_run") && (
          <div className="flex items-center gap-2">
            <select
              value={selectedDisasterId}
              onChange={(e) => setSelectedDisasterId(e.target.value)}
              className="rounded-md border border-[#E2E8F0] bg-white px-3 py-1.5 text-xs"
            >
              <option value="">All Active Disasters</option>
              {disasters
                .filter((d) => d.status === "ACTIVE")
                .map((d) => (
                  <option key={d.id} value={d.id}>
                    {d.name} ({d.source_type})
                  </option>
                ))}
            </select>
            <Button
              size="sm"
              disabled={triggerMutation.isPending}
              onClick={() => triggerMutation.mutate()}
            >
              <Play className="h-3.5 w-3.5" />
              {triggerMutation.isPending ? "Running 9 Agents..." : "Execute Supervisor Workflow"}
            </Button>
          </div>
        )}
      </div>

      {/* Human-in-the-Loop Approval Queue */}
      {pendingApprovals.length > 0 && (
        <Card className="p-4 border-l-4 border-l-[#D97706] bg-amber-50/30">
          <div className="flex items-center gap-2 text-sm font-semibold text-[#172B4D]">
            <ShieldCheck className="h-4 w-4 text-[#D97706]" />
            Pending Human Operator Approvals ({pendingApprovals.length})
          </div>
          <div className="mt-3 space-y-3">
            {pendingApprovals.map((ap) => (
              <div
                key={ap.id}
                className="flex flex-wrap items-center justify-between gap-3 rounded-md border border-[#E2E8F0] bg-white p-3"
              >
                <div>
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-bold text-[#172B4D]">{ap.title}</span>
                    <SourceBadge source={ap.source_type} />
                  </div>
                  <p className="mt-0.5 text-xs text-[#64748B]">{ap.summary}</p>
                </div>
                {hasPermission("approval:decide") && (
                  <div className="flex items-center gap-2">
                    <Button
                      size="sm"
                      variant="success"
                      disabled={approveMutation.isPending}
                      onClick={() => approveMutation.mutate(ap.id)}
                    >
                      <CheckCircle2 className="h-3.5 w-3.5" /> Approve & Dispatch
                    </Button>
                    <Button
                      size="sm"
                      variant="danger"
                      disabled={rejectMutation.isPending}
                      onClick={() => rejectMutation.mutate(ap.id)}
                    >
                      <XCircle className="h-3.5 w-3.5" /> Reject
                    </Button>
                  </div>
                )}
              </div>
            ))}
          </div>
        </Card>
      )}

      <div className="grid gap-6 lg:grid-cols-3">
        {/* Execution History */}
        <Card className="p-4 lg:col-span-1">
          <h2 className="text-sm font-semibold text-[#172B4D]">Workflow Runs</h2>
          <div className="mt-3 space-y-2">
            {runs.map((r) => (
              <button
                key={r.id}
                onClick={() => setSelectedRunId(r.id)}
                className={`w-full rounded-md border p-3 text-left transition-colors cursor-pointer ${
                  activeRunId === r.id
                    ? "border-[#2563EB] bg-blue-50/40"
                    : "border-[#E2E8F0] hover:bg-slate-50"
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-semibold text-[#172B4D]">
                    {r.workflow_name}
                  </span>
                  <StatusBadge value={r.status} />
                </div>
                <div className="mt-1.5 flex items-center gap-1.5">
                  <StatusBadge value={r.provider_used} />
                  <SourceBadge source={r.source_type} />
                  <span className="text-[10px] text-[#64748B] ml-auto">
                    {r.events_count} agents
                  </span>
                </div>
              </button>
            ))}
            {runs.length === 0 && (
              <p className="py-6 text-center text-xs text-[#64748B]">
                Click &quot;Execute Supervisor Workflow&quot; to run the 9-agent pipeline.
              </p>
            )}
          </div>
        </Card>

        {/* Agent Execution Details */}
        <div className="lg:col-span-2 space-y-4">
          {runDetail && (
            <>
              <Card className="p-4">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <Bot className="h-4 w-4 text-[#2563EB]" />
                    <h2 className="text-sm font-semibold text-[#172B4D]">
                      Agent Collaboration Trace
                    </h2>
                  </div>
                  <div className="flex items-center gap-2">
                    <StatusBadge value={runDetail.provider_used} />
                    <StatusBadge value={runDetail.status} />
                  </div>
                </div>
                {runDetail.output_summary?.headline && (
                  <p className="mt-2 rounded bg-[#F7F9FC] p-2.5 text-xs text-[#1E293B]">
                    {runDetail.output_summary.headline}
                  </p>
                )}

                <div className="mt-4 space-y-2.5">
                  {runDetail.events?.map((ev: any) => (
                    <div
                      key={ev.id}
                      className="rounded-md border border-[#E2E8F0] p-3 text-xs"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="font-semibold text-[#172B4D] uppercase">
                          {ev.agent_name.replaceAll("_", " ")}
                        </span>
                        <div className="flex items-center gap-2">
                          <span className="text-[11px] text-[#64748B]">
                            Confidence: {Math.round(ev.confidence * 100)}% • {ev.execution_ms}ms
                          </span>
                          <StatusBadge value={ev.status} />
                        </div>
                      </div>
                      <p className="mt-1 text-[11px] text-[#64748B]">
                        Sources: {ev.data_sources?.join(", ")}
                      </p>
                      <pre className="mt-2 max-h-28 overflow-auto rounded bg-slate-50 p-2 text-[10px] text-[#1E293B]">
                        {JSON.stringify(ev.findings, null, 2)}
                      </pre>
                    </div>
                  ))}
                </div>
              </Card>

              {runDetail.allocations?.length > 0 && (
                <Card className="p-4">
                  <h3 className="text-sm font-semibold text-[#172B4D]">
                    Explainable Resource Allocations
                  </h3>
                  <div className="mt-3 overflow-x-auto">
                    <table className="w-full text-left text-xs">
                      <thead className="border-b border-[#E2E8F0] text-[#64748B] uppercase">
                        <tr>
                          <th className="py-2">Item</th>
                          <th className="py-2">Requested</th>
                          <th className="py-2">Allocated</th>
                          <th className="py-2">Shortage</th>
                          <th className="py-2">Score</th>
                          <th className="py-2">Explanation</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-[#E2E8F0]">
                        {runDetail.allocations.map((a: any) => (
                          <tr key={a.id}>
                            <td className="py-2 font-medium text-[#172B4D]">{a.item_name}</td>
                            <td className="py-2">{a.requested_quantity}</td>
                            <td className="py-2 font-semibold text-[#16A34A]">
                              {a.allocated_quantity}
                            </td>
                            <td className="py-2 text-[#DC2626]">{a.shortage_quantity}</td>
                            <td className="py-2">{a.priority_score}</td>
                            <td className="py-2 text-[#64748B] max-w-xs">{a.explanation}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </Card>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
}
