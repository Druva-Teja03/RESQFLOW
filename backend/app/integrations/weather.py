from datetime import datetime, timezone
from typing import Any, Dict, Optional

import httpx

from app.core.config import settings
from app.core.logging import logger

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"

# Simple in-memory cache to avoid hammering Open-Meteo and to provide last-known values
_WEATHER_CACHE: Dict[str, Dict[str, Any]] = {}


async def fetch_weather_for_location(
    latitude: float, longitude: float, location_name: str = ""
) -> Dict[str, Any]:
    """
    Fetch current weather and short-term forecast from Open-Meteo.
    Clearly labels source as EXTERNAL_LIVE, EXTERNAL_CACHED, or SIMULATED_FALLBACK.
    Never represents a normal weather forecast as an official disaster warning.
    """
    cache_key = f"{round(latitude, 2)},{round(longitude, 2)}"
    now_iso = datetime.now(timezone.utc).isoformat()

    params = {
        "latitude": latitude,
        "longitude": longitude,
        "current": "temperature_2m,relative_humidity_2m,precipitation,rain,wind_speed_10m,weather_code",
        "hourly": "precipitation,wind_speed_10m",
        "forecast_days": 1,
        "timezone": "UTC",
    }

    try:
        async with httpx.AsyncClient(timeout=6.0) as client:
            resp = await client.get(OPEN_METEO_URL, params=params)
            resp.raise_for_status()
            data = resp.json()

        current = data.get("current", {})
        hourly = data.get("hourly", {})
        precip_list = hourly.get("precipitation", [])[:12]
        max_next_12h_precip = max(precip_list) if precip_list else 0.0

        result = {
            "location_name": location_name or f"{latitude:.3f}, {longitude:.3f}",
            "latitude": latitude,
            "longitude": longitude,
            "temperature_c": current.get("temperature_2m"),
            "humidity_pct": current.get("relative_humidity_2m"),
            "precipitation_mm": current.get("precipitation", 0.0),
            "rain_mm": current.get("rain", 0.0),
            "wind_speed_kmh": current.get("wind_speed_10m", 0.0),
            "weather_code": current.get("weather_code"),
            "max_next_12h_precip_mm": max_next_12h_precip,
            "provider": "Open-Meteo",
            "attribution": "Weather data by Open-Meteo.com (CC BY 4.0)",
            "source_status": "EXTERNAL_LIVE",
            "retrieved_at": now_iso,
            "is_official_warning": False,
            "advisory_note": "Meteorological observation/forecast only; not an official government disaster warning.",
        }
        _WEATHER_CACHE[cache_key] = result
        return result

    except Exception as exc:
        logger.warning(f"Open-Meteo fetch failed for ({latitude}, {longitude}): {exc}")
        cached: Optional[Dict[str, Any]] = _WEATHER_CACHE.get(cache_key)
        if cached:
            return {
                **cached,
                "source_status": "EXTERNAL_CACHED",
                "fallback_reason": "Live weather API unavailable; showing last successful update.",
            }

        return {
            "location_name": location_name or f"{latitude:.3f}, {longitude:.3f}",
            "latitude": latitude,
            "longitude": longitude,
            "temperature_c": 27.5,
            "humidity_pct": 84,
            "precipitation_mm": 14.2,
            "rain_mm": 14.2,
            "wind_speed_kmh": 34.0,
            "weather_code": 63,
            "max_next_12h_precip_mm": 22.0,
            "provider": f"{settings.WEATHER_PROVIDER}_fallback",
            "attribution": "Simulated fallback weather baseline (external API unreachable)",
            "source_status": "SIMULATED_FALLBACK",
            "retrieved_at": now_iso,
            "is_official_warning": False,
            "advisory_note": "Simulated fallback weather data; external weather service was unreachable.",
        }
