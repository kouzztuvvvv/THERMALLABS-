from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import httpx

from config import settings

GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"


async def geocode(city_name: str, country: str = "India") -> dict[str, Any]:
    async with httpx.AsyncClient(timeout=settings.open_meteo_timeout) as client:
        response = await client.get(GEOCODE_URL, params={"name": city_name, "count": 10, "language": "en", "format": "json"})
        response.raise_for_status()
    results = response.json().get("results", [])
    match = next((r for r in results if r.get("country", "").lower() == country.lower()), None)
    if not match:
        raise ValueError(f"Could not find {city_name} in {country} via Open-Meteo geocoding")
    return {"latitude": match["latitude"], "longitude": match["longitude"], "state": match.get("admin1")}


async def current_weather(latitude: float, longitude: float) -> dict[str, Any]:
    params = {"latitude": latitude, "longitude": longitude,
              "current": "temperature_2m,relative_humidity_2m,apparent_temperature,weather_code,wind_speed_10m",
              "hourly": "temperature_2m", "past_days": 1, "forecast_days": 1, "timezone": "UTC"}
    async with httpx.AsyncClient(timeout=settings.open_meteo_timeout) as client:
        response = await client.get(FORECAST_URL, params=params)
        response.raise_for_status()
    body = response.json()
    current = body.get("current") or {}
    temps = (body.get("hourly") or {}).get("temperature_2m") or []
    # Rolling local baseline approximates rural reference when no rural station is configured.
    baseline = sum(temps) / len(temps) if temps else current.get("temperature_2m", 0)
    temp = current.get("temperature_2m")
    delta = round(float(temp) - float(baseline), 2) if temp is not None else 0.0
    intensity = "low" if delta < 2 else "moderate" if delta < 4 else "high"
    return {"recorded_at": current.get("time") or datetime.now(timezone.utc).isoformat(),
            "temperature_c": temp, "feels_like_c": current.get("apparent_temperature"),
            "humidity_percent": current.get("relative_humidity_2m"), "weather_code": current.get("weather_code"),
            "wind_speed_kmh": current.get("wind_speed_10m"), "uhi_delta_c": delta, "uhi_intensity": intensity}
