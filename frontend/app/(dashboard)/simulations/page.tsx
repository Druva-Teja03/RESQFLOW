"use client";

import React from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AlertOctagon,
  FastForward,
  FlaskConical,
  Pause,
  Play,
  RotateCcw,
} from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import {
  Button,
  Card,
  ErrorState,
  LoadingSkeleton,
  StatusBadge,
} from "@/components/ui/primitives";

export default function SimulationsPage() {
  const { hasPermission } = useAuth();
  const queryClient = useQueryClient();

  const { data: simulations = [], isLoading, error, refetch } = useQuery<any[]>({
    queryKey: ["simulations"],
    queryFn: () => apiFetch<any[]>("/simulations"),
  });

  const actionMutation = useMutation({
    mutationFn: ({ id, action, body }: { id: string; action: string; body?: any }) =>
      apiFetch(`/simulations/${id}/${action}`, {
        method: "POST",
        body: body ? JSON.stringify(body) : undefined,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["simulations"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-overview"] });
      queryClient.invalidateQueries({ queryKey: ["disasters"] });
      queryClient.invalidateQueries({ queryKey: ["deliveries"] });
      queryClient.invalidateQueries({ queryKey: ["approvals"] });
    },
  });

  if (isLoading) return <LoadingSkeleton rows={5} />;
  if (error) return <ErrorState message={(error as Error).message} onRetry={() => refetch()} />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-[#172B4D]">
          Disaster Simulation Workspace
        </h1>
        <p className="text-xs text-[#64748B]">
          Reproducible seeded disaster scenarios. All simulated records are tagged{" "}
          <strong>SIMULATED</strong> and resetting never affects genuine operational data.
        </p>
      </div>

      <div className="grid gap-4">
        {simulations.map((sim) => (
          <Card key={sim.id} className="p-5">
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div>
                <div className="flex items-center gap-2">
                  <FlaskConical className="h-4 w-4 text-purple-600" />
                  <h2 className="text-sm font-bold text-[#172B4D]">{sim.name}</h2>
                  <StatusBadge value={sim.status} />
                  <StatusBadge value="SIMULATED" />
                </div>
                <p className="mt-1 text-xs text-[#64748B]">
                  Scenario: {sim.scenario_type} • Seed: {sim.random_seed} • Speed:{" "}
                  {sim.speed_multiplier}x • Target: {sim.config?.location_name}
                </p>
              </div>

              {hasPermission("simulation:run") && (
                <div className="flex flex-wrap items-center gap-2">
                  {sim.status === "READY" && (
                    <Button
                      size="sm"
                      disabled={actionMutation.isPending}
                      onClick={() => actionMutation.mutate({ id: sim.id, action: "start" })}
                    >
                      <Play className="h-3.5 w-3.5" /> Start Scenario
                    </Button>
                  )}
                  {sim.status === "RUNNING" && (
                    <>
                      <Button
                        size="sm"
                        variant="secondary"
                        disabled={actionMutation.isPending}
                        onClick={() => actionMutation.mutate({ id: sim.id, action: "tick" })}
                      >
                        <FastForward className="h-3.5 w-3.5" /> Advance Vehicle Tick
                      </Button>
                      <Button
                        size="sm"
                        variant="danger"
                        disabled={actionMutation.isPending}
                        onClick={() =>
                          actionMutation.mutate({
                            id: sim.id,
                            action: "inject-road-closure",
                            body: {},
                          })
                        }
                      >
                        <AlertOctagon className="h-3.5 w-3.5" /> Inject Road Closure
                      </Button>
                      <Button
                        size="sm"
                        variant="secondary"
                        onClick={() => actionMutation.mutate({ id: sim.id, action: "pause" })}
                      >
                        <Pause className="h-3.5 w-3.5" /> Pause
                      </Button>
                    </>
                  )}
                  {sim.status === "PAUSED" && (
                    <Button
                      size="sm"
                      onClick={() => actionMutation.mutate({ id: sim.id, action: "resume" })}
                    >
                      <Play className="h-3.5 w-3.5" /> Resume
                    </Button>
                  )}
                  <Button
                    size="sm"
                    variant="secondary"
                    disabled={actionMutation.isPending}
                    onClick={() => actionMutation.mutate({ id: sim.id, action: "reset" })}
                  >
                    <RotateCcw className="h-3.5 w-3.5" /> Reset
                  </Button>
                </div>
              )}
            </div>

            {sim.events?.length > 0 && (
              <div className="mt-4 border-t border-[#E2E8F0] pt-3">
                <p className="text-[11px] font-semibold text-[#172B4D] mb-2">
                  Simulation Execution History
                </p>
                <div className="space-y-1.5 max-h-36 overflow-y-auto">
                  {sim.events.map((ev: any) => (
                    <div
                      key={ev.id}
                      className="flex items-center justify-between text-xs text-[#64748B]"
                    >
                      <span>
                        <strong className="text-[#1E293B]">{ev.event_type}</strong>: {ev.title}
                      </span>
                      <span className="text-[10px]">
                        {new Date(ev.occurred_at).toLocaleTimeString()}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </Card>
        ))}
      </div>
    </div>
  );
}
