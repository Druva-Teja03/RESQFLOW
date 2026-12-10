import math
from typing import Dict, List, Tuple

EARTH_RADIUS_KM = 6371.0


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate great-circle distance in kilometers between two WGS84 points."""
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)

    a = math.sin(dphi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return round(EARTH_RADIUS_KM * c, 3)


def point_to_segment_distance_km(
    px: float, py: float, ax: float, ay: float, bx: float, by: float
) -> float:
    """Approximate minimum distance in km from point (px, py) to segment (ax, ay)-(bx, by)."""
    # Convert lat/lon to local equirectangular km around midpoint
    mid_lat = math.radians((ax + bx + px) / 3.0)
    kx = 111.32 * math.cos(mid_lat)
    ky = 110.574

    p_x, p_y = py * kx, px * ky
    a_x, a_y = ay * kx, ax * ky
    b_x, b_y = by * kx, bx * ky

    abx = b_x - a_x
    aby = b_y - a_y
    ab_len_sq = abx * abx + aby * aby
    if ab_len_sq < 1e-9:
        return math.hypot(p_x - a_x, p_y - a_y)

    t = max(0.0, min(1.0, ((p_x - a_x) * abx + (p_y - a_y) * aby) / ab_len_sq))
    proj_x = a_x + t * abx
    proj_y = a_y + t * aby
    return round(math.hypot(p_x - proj_x, p_y - proj_y), 3)


def generate_route_waypoints(
    origin_lat: float,
    origin_lon: float,
    dest_lat: float,
    dest_lon: float,
    steps: int = 8,
    detour_offset: Tuple[float, float] = (0.0, 0.0),
) -> List[Dict[str, float]]:
    """Generate deterministic curved waypoints between origin and destination."""
    waypoints: List[Dict[str, float]] = []
    for i in range(steps + 1):
        t = i / steps
        # Slight sinusoidal curve so routes look realistic on map, plus optional detour
        curve = math.sin(t * math.pi)
        lat = origin_lat + (dest_lat - origin_lat) * t + detour_offset[0] * curve
        lon = origin_lon + (dest_lon - origin_lon) * t + detour_offset[1] * curve
        waypoints.append({"lat": round(lat, 6), "lon": round(lon, 6)})
    return waypoints
