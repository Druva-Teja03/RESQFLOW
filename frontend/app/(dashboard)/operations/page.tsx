"use client";

import React, { useMemo, useState } from "react";
import dynamic from "next/dynamic";
import { useMutation, useQuery } from "@tanstack/react-query";
import { Compass } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { Button, Card, StatusBadge } from "@/components/ui/primitives";
import type { MapMarker, MapRouteLine } from "@/components/maps/OperationsMap";

const OperationsMap = dynamic(
  () => import("@/components/maps/OperationsMap").then((m) => m.OperationsMap),
  { ssr: false, loading: () => <div className="h-[520px] animate-pulse rounded-lg bg-slate-200" /> }
);

export default function OperationsMapPage() {
  const [routeCalc, setRouteCalc] = useState<any>(null);
  const [originIdx, setOriginIdx] = useState(0);
  const [destLat, setDestLat] = useState(12.3869);
  const [destLon, setDestLon] = useState(75.5292);

  const { data: disasters = [] } = useQuery<any[]>({
    queryKey: ["disasters"],
    queryFn: () => apiFetch<any[]>("/disasters"),
  });
  const { data: warehouses = [] } = useQuery<any[]>({
    queryKey: ["warehouses"],
    queryFn: () => apiFetch<any[]>("/warehouses"),
  });
  const { data: suppliers = [] } = useQuery<any[]>({
    queryKey: ["suppliers"],
    queryFn: () => apiFetch<any[]>("/suppliers"),
  });
  const { data: vehicles = [] } = useQuery<any[]>({
    queryKey: ["vehicles"],
    queryFn: () => apiFetch<any[]>("/vehicles"),
  });
  const { data: requests = [] } = useQuery<any[]>({
    queryKey: ["emergency-requests"],
    queryFn: () => apiFetch<any[]>("/emergency-requests"),
  });
  const { data: hazards = [] } = useQuery<any[]>({
    queryKey: ["route-hazards"],
    queryFn: () => apiFetch<any[]>("/route-hazards"),
  });
  const { data: deliveries = [] } = useQuery<any[]>({
    queryKey: ["deliveries"],
    queryFn: () => apiFetch<any[]>("/deliveries"),
  });

  const recommendMutation = useMutation({
    mutationFn: () => {
      const wh = warehouses[originIdx];
      return apiFetch("/route-planning/recommend", {
        method: "POST",
        body: JSON.stringify({
          origin_lat: wh.latitude,
          origin_lon: wh.longitude,
          origin_name: wh.name,
          destination_lat: destLat,
          destination_lon: destLon,
          destination_name: "Selected Relief Target",
        }),
      });
    },
    onSuccess: (data) => setRouteCalc(data),
  });

  const markers: MapMarker[] = useMemo(() => {
    const m: MapMarker[] = [];
    disasters.forEach((d) =>
      m.push({
        id: d.id,
        type: "disaster",
        title: d.name,
        subtitle: d.location_name,
        lat: d.latitude,
        lon: d.longitude,
        severity: d.severity,
        source_type: d.source_type,
      })
    );
    warehouses.forEach((w) =>
      m.push({
        id: w.id,
        type: "warehouse",
        title: w.name,
        subtitle: `Stock: ${w.total_available_units}`,
        lat: w.latitude,
        lon: w.longitude,
        source_type: w.source_type,
      })
    );
    suppliers.forEach((s) =>
      m.push({
        id: s.id,
        type: "supplier",
        title: s.name,
        subtitle: s.organisation_type,
        lat: s.latitude,
        lon: s.longitude,
        source_type: s.source_type,
      })
    );
    vehicles.forEach((v) =>
      m.push({
        id: v.id,
        type: "vehicle",
        title: v.registration_number,
        subtitle: `${v.vehicle_type} • ${v.availability}`,
        lat: v.latitude,
        lon: v.longitude,
        source_type: v.gps_source,
      })
    );
    requests.forEach((r) =>
      m.push({
        id: r.id,
        type: "request",
        title: r.request_code,
        subtitle: r.location_name,
        lat: r.latitude,
        lon: r.longitude,
        severity: r.priority,
        source_type: r.source_type,
      })
    );
    hazards.forEach((h) =>
      m.push({
        id: h.id,
        type: "hazard",
        title: h.title,
        subtitle: h.hazard_type,
        lat: h.latitude,
        lon: h.longitude,
        severity: h.severity,
        source_type: h.source_type,
      })
    );
    return m;
  }, [disasters, warehouses, suppliers, vehicles, requests, hazards]);

  const routes: MapRouteLine[] = useMemo(() => {
    const list: MapRouteLine[] = deliveries
      .filter((d) => d.route?.waypoints?.length >= 2)
      .map((d) => ({
        id: d.id,
        risk_status: d.route.risk_status,
        waypoints: d.route.waypoints,
      }));
    if (routeCalc?.waypoints?.length >= 2) {
      list.push({
        id: "calculated-preview",
        risk_status: routeCalc.risk_status,
        waypoints: routeCalc.waypoints,
      });
    }
    return list;
  }, [deliveries, routeCalc]);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-[#172B4D]">Live Geospatial Operations Map</h1>
        <p className="text-xs text-[#64748B]">
          Unified situational awareness across disasters, depots, suppliers, fleet GPS, hazards, and active routes
        </p>
      </div>

      <OperationsMap markers={markers} routes={routes} heightClass="h-[520px]" />

      {/* Intelligent Route Risk Planner */}
      <Card className="p-4">
        <div className="flex items-center gap-2 text-sm font-semibold text-[#172B4D]">
          <Compass className="h-4 w-4 text-[#2563EB]" />
          Intelligent Route Risk Evaluator
        </div>
        <div className="mt-3 grid gap-3 md:grid-cols-4">
          <select
            value={originIdx}
            onChange={(e) => setOriginIdx(parseInt(e.target.value, 10))}
            className="rounded-md border border-[#E2E8F0] px-3 py-2 text-xs"
          >
            {warehouses.map((w, i) => (
              <option key={w.id} value={i}>
                From: {w.name}
              </option>
            ))}
          </select>
          <input
            type="number"
            step="0.0001"
            value={destLat}
            onChange={(e) => setDestLat(parseFloat(e.target.value))}
            placeholder="Dest Latitude"
            className="rounded-md border border-[#E2E8F0] px-3 py-2 text-xs"
          />
          <input
            type="number"
            step="0.0001"
            value={destLon}
            onChange={(e) => setDestLon(parseFloat(e.target.value))}
            placeholder="Dest Longitude"
            className="rounded-md border border-[#E2E8F0] px-3 py-2 text-xs"
          />
          <Button
            size="sm"
            disabled={warehouses.length === 0 || recommendMutation.isPending}
            onClick={() => recommendMutation.mutate()}
          >
            Evaluate Route Risk
          </Button>
        </div>

        {routeCalc && (
          <div className="mt-4 rounded-md border border-[#E2E8F0] bg-[#F7F9FC] p-3 text-xs space-y-1.5">
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-semibold text-[#172B4D]">
                {routeCalc.origin_name} → {routeCalc.destination_name}
              </span>
              <StatusBadge value={routeCalc.risk_status} />
              <span className="text-[#64748B]">
                {routeCalc.distance_km} km • {routeCalc.estimated_duration_min} min • Confidence:{" "}
                {Math.round(routeCalc.confidence * 100)}% • Source: {routeCalc.data_source}
              </span>
            </div>
            {routeCalc.hazards_detected?.length > 0 && (
              <p className="text-[#DC2626]">
                Hazards intersecting route:{" "}
                {routeCalc.hazards_detected.map((h: any) => h.title).join(", ")}
              </p>
            )}
            {routeCalc.alternative_route && (
              <p className="text-[#0D9488]">
                Detour available: {routeCalc.alternative_route.distance_km} km (
                {routeCalc.alternative_route.risk_status})
              </p>
            )}
          </div>
        )}
      </Card>
    </div>
  );
}
