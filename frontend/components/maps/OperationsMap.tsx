"use client";

import React, { useEffect, useRef, useState } from "react";
import maplibregl from "maplibre-gl";
import { Layers, MapPin } from "lucide-react";
import { Card, StatusBadge } from "@/components/ui/primitives";

export interface MapMarker {
  id: string;
  type: "disaster" | "warehouse" | "vehicle" | "request" | "hazard" | "supplier";
  title: string;
  subtitle?: string;
  lat: number;
  lon: number;
  severity?: string;
  source_type?: string;
}

export interface MapRouteLine {
  id: string;
  risk_status: string;
  waypoints: { lat: number; lon: number }[];
}

const MARKER_COLORS: Record<string, string> = {
  disaster: "#DC2626",
  warehouse: "#2563EB",
  vehicle: "#0D9488",
  request: "#D97706",
  hazard: "#991B1B",
  supplier: "#7C3AED",
};

export function OperationsMap({
  markers,
  routes = [],
  heightClass = "h-[420px]",
}: {
  markers: MapMarker[];
  routes?: MapRouteLine[];
  heightClass?: string;
}) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<maplibregl.Map | null>(null);
  const markerRefs = useRef<maplibregl.Marker[]>([]);

  const [selected, setSelected] = useState<MapMarker | null>(null);
  const [layers, setLayers] = useState({
    disaster: true,
    warehouse: true,
    vehicle: true,
    request: true,
    hazard: true,
    supplier: true,
  });

  const hasGoogleKey = Boolean(process.env.NEXT_PUBLIC_GOOGLE_MAPS_API_KEY);
  const providerLabel = hasGoogleKey
    ? "Google Maps Key Configured (MapLibre OSM Fallback Active)"
    : "MapLibre GL + OpenStreetMap (Free-Tier Fallback)";

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;

    const map = new maplibregl.Map({
      container: containerRef.current,
      style: {
        version: 8,
        sources: {
          osm: {
            type: "raster",
            tiles: ["https://tile.openstreetmap.org/{z}/{x}/{y}.png"],
            tileSize: 256,
            attribution: "© OpenStreetMap contributors",
          },
        },
        layers: [
          {
            id: "osm-tiles",
            type: "raster",
            source: "osm",
            minzoom: 0,
            maxzoom: 19,
          },
        ],
      },
      center: [75.7139, 14.5204], // Karnataka center
      zoom: 6.2,
    });

    map.addControl(new maplibregl.NavigationControl(), "top-right");
    mapRef.current = map;

    return () => {
      map.remove();
      mapRef.current = null;
    };
  }, []);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;

    // Clear existing DOM markers
    markerRefs.current.forEach((m) => m.remove());
    markerRefs.current = [];

    const visibleMarkers = markers.filter((m) => layers[m.type]);
    visibleMarkers.forEach((m) => {
      if (Number.isNaN(m.lat) || Number.isNaN(m.lon)) return;
      const el = document.createElement("div");
      el.style.width = m.type === "disaster" ? "16px" : "13px";
      el.style.height = m.type === "disaster" ? "16px" : "13px";
      el.style.borderRadius = m.type === "warehouse" ? "3px" : "9999px";
      el.style.backgroundColor = MARKER_COLORS[m.type] || "#172B4D";
      el.style.border = "2px solid #FFFFFF";
      el.style.boxShadow = "0 1px 4px rgba(0,0,0,0.35)";
      el.style.cursor = "pointer";
      el.title = `${m.type.toUpperCase()}: ${m.title}`;
      el.addEventListener("click", () => setSelected(m));

      const marker = new maplibregl.Marker({ element: el })
        .setLngLat([m.lon, m.lat])
        .addTo(map);
      markerRefs.current.push(marker);
    });

    // Render Route Polylines when style is loaded
    const addRoutes = () => {
      if (map.getLayer("resqflow-routes-layer")) {
        map.removeLayer("resqflow-routes-layer");
      }
      if (map.getSource("resqflow-routes")) {
        map.removeSource("resqflow-routes");
      }
      const features = routes
        .filter((r) => r.waypoints && r.waypoints.length >= 2)
        .map((r) => ({
          type: "Feature" as const,
          properties: { risk_status: r.risk_status },
          geometry: {
            type: "LineString" as const,
            coordinates: r.waypoints.map((w) => [w.lon, w.lat]),
          },
        }));

      map.addSource("resqflow-routes", {
        type: "geojson",
        data: {
          type: "FeatureCollection",
          features,
        },
      });
      map.addLayer({
        id: "resqflow-routes-layer",
        type: "line",
        source: "resqflow-routes",
        paint: {
          "line-color": [
            "match",
            ["get", "risk_status"],
            "BLOCKED",
            "#DC2626",
            "CAUTION",
            "#D97706",
            "#2563EB",
          ],
          "line-width": 3,
          "line-opacity": 0.85,
        },
      });
    };

    if (map.isStyleLoaded()) {
      addRoutes();
    } else {
      map.once("load", addRoutes);
    }
  }, [markers, routes, layers]);

  return (
    <Card className="overflow-hidden">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#E2E8F0] bg-slate-50/70 px-3 py-2">
        <div className="flex items-center gap-2 text-xs text-[#64748B]">
          <Layers className="h-3.5 w-3.5 text-[#2563EB]" />
          <span className="font-medium text-[#172B4D]">{providerLabel}</span>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {(Object.keys(layers) as Array<keyof typeof layers>).map((k) => (
            <label
              key={k}
              className="flex items-center gap-1 text-[11px] font-medium text-[#1E293B] cursor-pointer"
            >
              <input
                type="checkbox"
                checked={layers[k]}
                onChange={() => setLayers((prev) => ({ ...prev, [k]: !prev[k] }))}
                className="rounded border-slate-300"
              />
              <span
                className="inline-block h-2 w-2 rounded-full"
                style={{ backgroundColor: MARKER_COLORS[k] }}
              />
              <span className="capitalize">{k}s</span>
            </label>
          ))}
        </div>
      </div>

      <div className={`relative w-full ${heightClass}`}>
        <div ref={containerRef} className="h-full w-full" />
        {selected && (
          <div className="absolute bottom-3 left-3 z-10 w-72 rounded-lg border border-[#E2E8F0] bg-white p-3 shadow-md">
            <div className="flex items-start justify-between gap-2">
              <div className="flex items-center gap-1.5">
                <MapPin className="h-3.5 w-3.5 text-[#2563EB]" />
                <span className="text-xs font-semibold text-[#172B4D]">
                  {selected.title}
                </span>
              </div>
              <button
                onClick={() => setSelected(null)}
                className="text-xs text-[#64748B] hover:text-[#1E293B] cursor-pointer"
              >
                ✕
              </button>
            </div>
            {selected.subtitle && (
              <p className="mt-1 text-[11px] text-[#64748B]">{selected.subtitle}</p>
            )}
            <div className="mt-2 flex items-center gap-1.5">
              <StatusBadge value={selected.type.toUpperCase()} />
              {selected.severity && <StatusBadge value={selected.severity} />}
              {selected.source_type && <StatusBadge value={selected.source_type} />}
            </div>
            <p className="mt-1.5 text-[10px] text-[#64748B]">
              {selected.lat.toFixed(4)}, {selected.lon.toFixed(4)}
            </p>
          </div>
        )}
      </div>
    </Card>
  );
}
