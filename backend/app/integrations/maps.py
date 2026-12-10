from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

import httpx

from app.core.config import settings
from app.core.logging import logger
from app.utils.geo import generate_route_waypoints, haversine_km, point_to_segment_distance_km


async def compute_route_with_risk(
    origin_lat: float,
    origin_lon: float,
    origin_name: str,
    dest_lat: float,
    dest_lon: float,
    dest_name: str,
    hazards: List[Dict[str, Any]],
    disasters: List[Dict[str, Any]],
    vehicle_type: str = "MINI_TRUCK",
) -> Dict[str, Any]:
    """
    Compute route recommendation using Google Maps Routes API if configured,
    or deterministic simulated road graph fallback.
    Evaluates route against known hazards & disaster zones and assigns a risk status:
    SAFE_AS_REPORTED | CAUTION | BLOCKED | UNKNOWN
    """
    now_iso = datetime.now(timezone.utc).isoformat()
    waypoints: List[Dict[str, float]] = []
    distance_km = 0.0
    duration_min = 0.0
    data_source = "SIMULATED_ROAD_GRAPH"

    if settings.google_maps_configured:
        try:
            gmaps_result = await _fetch_google_route(origin_lat, origin_lon, dest_lat, dest_lon)
            if gmaps_result:
                waypoints = gmaps_result["waypoints"]
                distance_km = gmaps_result["distance_km"]
                duration_min = gmaps_result["duration_min"]
                data_source = "GOOGLE_MAPS_ROUTES_API"
        except Exception as exc:
            logger.warning(f"Google Maps Routes API fallback triggered: {exc}")

    if not waypoints:
        straight_km = haversine_km(origin_lat, origin_lon, dest_lat, dest_lon)
        # Road tortuosity factor 1.28x for realistic road distance
        distance_km = round(max(1.5, straight_km * 1.28), 2)
        avg_speed_kmh = 38.0 if vehicle_type in ("HEAVY_TRUCK", "WATER_TANKER") else 46.0
        duration_min = round((distance_km / avg_speed_kmh) * 60.0, 1)
        waypoints = generate_route_waypoints(origin_lat, origin_lon, dest_lat, dest_lon, steps=10)

    hazards_detected, risk_score, risk_status = _evaluate_route_hazards(
        waypoints, hazards, disasters
    )

    alternative_route: Optional[Dict[str, Any]] = None
    if risk_status in ("BLOCKED", "CAUTION"):
        # Compute deterministic northern/eastern detour around hazard
        detour_waypoints = generate_route_waypoints(
            origin_lat, origin_lon, dest_lat, dest_lon, steps=10, detour_offset=(0.08, 0.08)
        )
        alt_hazards, alt_score, alt_status = _evaluate_route_hazards(
            detour_waypoints, hazards, disasters
        )
        if alt_score <= risk_score:
            alt_dist = round(distance_km * 1.24, 2)
            alt_dur = round(duration_min * 1.28, 1)
            alternative_route = {
                "distance_km": alt_dist,
                "estimated_duration_min": alt_dur,
                "risk_status": alt_status,
                "risk_score": alt_score,
                "waypoints": detour_waypoints,
                "hazards_detected": alt_hazards,
                "note": "Detour route avoiding primary hazard corridor",
            }

    confidence = 0.85 if data_source == "GOOGLE_MAPS_ROUTES_API" else 0.72
    if risk_status == "UNKNOWN":
        confidence = 0.45

    return {
        "origin_name": origin_name,
        "origin_lat": origin_lat,
        "origin_lon": origin_lon,
        "destination_name": dest_name,
        "destination_lat": dest_lat,
        "destination_lon": dest_lon,
        "distance_km": distance_km,
        "estimated_duration_min": duration_min,
        "risk_status": risk_status,
        "risk_score": risk_score,
        "confidence": confidence,
        "waypoints": waypoints,
        "hazards_detected": hazards_detected,
        "alternative_route": alternative_route,
        "data_source": data_source,
        "evaluated_at": now_iso,
        "requires_human_approval": risk_status in ("BLOCKED", "CAUTION"),
    }


def _evaluate_route_hazards(
    waypoints: List[Dict[str, float]],
    hazards: List[Dict[str, Any]],
    disasters: List[Dict[str, Any]],
) -> Tuple[List[Dict[str, Any]], float, str]:
    detected: List[Dict[str, Any]] = []
    max_risk = 0.1

    for i in range(len(waypoints) - 1):
        a = waypoints[i]
        b = waypoints[i + 1]
        for h in hazards:
            if h.get("status", "ACTIVE") != "ACTIVE":
                continue
            dist = point_to_segment_distance_km(
                h["latitude"], h["longitude"], a["lat"], a["lon"], b["lat"], b["lon"]
            )
            radius = float(h.get("radius_km", 2.0))
            if dist <= radius:
                if not any(d.get("id") == str(h.get("id")) for d in detected):
                    detected.append(
                        {
                            "id": str(h.get("id", "")),
                            "title": h.get("title", "Road Hazard"),
                            "type": h.get("hazard_type", "ROAD_CLOSURE"),
                            "severity": h.get("severity", "HIGH"),
                            "distance_to_route_km": dist,
                        }
                    )
                if h.get("hazard_type") == "ROAD_CLOSURE" or h.get("severity") == "CRITICAL":
                    max_risk = max(max_risk, 0.92)
                else:
                    max_risk = max(max_risk, 0.62)

        for dis in disasters:
            if dis.get("status", "ACTIVE") != "ACTIVE":
                continue
            dist = point_to_segment_distance_km(
                dis["latitude"], dis["longitude"], a["lat"], a["lon"], b["lat"], b["lon"]
            )
            zone_radius = float(dis.get("affected_radius_km", 10.0)) * 0.45
            if dist <= zone_radius:
                if not any(d.get("id") == f"dis-{dis.get('id')}" for d in detected):
                    detected.append(
                        {
                            "id": f"dis-{dis.get('id', '')}",
                            "title": f"Disaster Zone: {dis.get('name', 'Active Disaster')}",
                            "type": "DISASTER_ZONE",
                            "severity": dis.get("severity", "HIGH"),
                            "distance_to_route_km": dist,
                        }
                    )
                if dis.get("severity") in ("CRITICAL", "HIGH"):
                    max_risk = max(max_risk, 0.58)
                else:
                    max_risk = max(max_risk, 0.35)

    if max_risk >= 0.85:
        status = "BLOCKED"
    elif max_risk >= 0.45:
        status = "CAUTION"
    else:
        status = "SAFE_AS_REPORTED"

    return detected, round(max_risk, 2), status


async def _fetch_google_route(
    origin_lat: float, origin_lon: float, dest_lat: float, dest_lon: float
) -> Optional[Dict[str, Any]]:
    url = "https://routes.googleapis.com/directions/v2:computeRoutes"
    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": settings.GOOGLE_MAPS_SERVER_API_KEY,
        "X-Goog-FieldMask": "routes.duration,routes.distanceMeters,routes.polyline.encodedPolyline",
    }
    body = {
        "origin": {"location": {"latLng": {"latitude": origin_lat, "longitude": origin_lon}}},
        "destination": {"location": {"latLng": {"latitude": dest_lat, "longitude": dest_lon}}},
        "travelMode": "DRIVE",
    }
    async with httpx.AsyncClient(timeout=8.0) as client:
        resp = await client.post(url, json=body, headers=headers)
        resp.raise_for_status()
        data = resp.json()

    routes = data.get("routes", [])
    if not routes:
        return None
    route = routes[0]
    dist_km = round(route.get("distanceMeters", 0) / 1000.0, 2)
    dur_sec = int(str(route.get("duration", "0s")).rstrip("s") or 0)
    dur_min = round(dur_sec / 60.0, 1)
    waypoints = generate_route_waypoints(origin_lat, origin_lon, dest_lat, dest_lon, steps=10)
    return {"distance_km": dist_km, "duration_min": dur_min, "waypoints": waypoints}
