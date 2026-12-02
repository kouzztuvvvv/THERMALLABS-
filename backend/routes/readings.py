from statistics import mean

from fastapi import APIRouter, HTTPException, Query

from db import get_city, list_cities, list_readings, save_reading
from models import IngestRequest, ThermalReading, UhiSummary
from services.open_meteo import current_weather, geocode

router = APIRouter(prefix="/api", tags=["readings", "analytics"])


@router.get("/readings", response_model=list[ThermalReading])
def readings(city_id: str | None = None, city_name: str | None = None,
             limit: int = Query(100, ge=1, le=1000)) -> list[dict]:
    try:
        return list_readings(city_id, city_name, limit)
    except Exception as exc:
        raise HTTPException(502, f"Could not fetch readings: {exc}") from exc


async def ingest_city(city: dict) -> dict:
    name = city.get("name") or city.get("city_name")
    latitude, longitude = city.get("latitude"), city.get("longitude")
    if latitude is None or longitude is None:
        coords = await geocode(name, city.get("country", "India"))
        latitude, longitude = coords["latitude"], coords["longitude"]
        city = {**city, **coords}
    weather = await current_weather(float(latitude), float(longitude))
    return save_reading({"city_id": city.get("id"), "city_name": name, **weather})


@router.post("/readings/ingest", response_model=ThermalReading | list[ThermalReading])
async def ingest(request: IngestRequest) -> dict | list[dict]:
    if request.all_cities:
        try:
            tracked = list_cities()
            if not tracked:
                raise HTTPException(400, "No tracked cities are available to ingest")
            # Sequential requests limit load on the public weather service.
            result = []
            for city in tracked:
                try:
                    result.append(await ingest_city(city))
                except Exception as exc:
                    raise HTTPException(502, f"Ingest failed for {city.get('name')}: {exc}") from exc
            return result  # response schema is widened below via OpenAPI route handling
        except HTTPException:
            raise
        except Exception as exc:
            raise HTTPException(502, f"Could not ingest tracked cities: {exc}") from exc
    if request.city_id is None and not request.city_name:
        raise HTTPException(400, "Provide city_id, city_name, or set all_cities=true")
    try:
        city = get_city(request.city_id, request.city_name)
        if city is None and request.city_name:
            # A one-off request can ingest a city that has not been added to tracking yet.
            city = {"name": request.city_name, "country": "India"}
        if city is None:
            raise HTTPException(404, "Tracked city was not found")
        return await ingest_city(city)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(502, f"Open-Meteo ingest failed: {exc}") from exc


@router.get("/analytics/uhi-summary", response_model=UhiSummary)
def uhi_summary() -> dict:
    try:
        latest: list[dict] = []
        for city in list_cities():
            items = list_readings(city.get("id"), city.get("name"), 1)
            if items:
                latest.append(items[0])
        temps = [float(r["temperature_c"]) for r in latest if r.get("temperature_c") is not None]
        deltas = [float(r["uhi_delta_c"]) for r in latest if r.get("uhi_delta_c") is not None]
        hottest = sorted(latest, key=lambda r: float(r.get("temperature_c") or -999), reverse=True)[:5]
        return {"count": len(latest), "max_temperature_c": max(temps) if temps else None,
                "mean_temperature_c": mean(temps) if temps else None, "min_temperature_c": min(temps) if temps else None,
                "mean_uhi_delta_c": mean(deltas) if deltas else None,
                "hottest_cities": [{"city_id": r.get("city_id"), "city_name": r.get("city_name"),
                                    "temperature_c": r.get("temperature_c"), "uhi_delta_c": r.get("uhi_delta_c"),
                                    "uhi_intensity": r.get("uhi_intensity"), "recorded_at": r.get("recorded_at")} for r in hottest]}
    except Exception as exc:
        raise HTTPException(502, f"Could not calculate UHI summary: {exc}") from exc
