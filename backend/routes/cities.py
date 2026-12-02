from fastapi import APIRouter, HTTPException

from db import list_cities, upsert_city
from models import City
from services.open_meteo import geocode

router = APIRouter(prefix="/api/cities", tags=["cities"])


@router.get("", response_model=list[City])
def cities(search: str | None = None, state: str | None = None) -> list[dict]:
    try:
        return list_cities(search, state)
    except Exception as exc:
        raise HTTPException(502, f"Could not fetch cities: {exc}") from exc


@router.post("", response_model=City, status_code=201)
async def add_city(city: City) -> dict:
    payload = city.model_dump(exclude={"id"}, exclude_none=True)
    if payload.get("latitude") is None or payload.get("longitude") is None:
        try:
            payload.update(await geocode(payload["name"], payload.get("country", "India")))
        except Exception as exc:
            raise HTTPException(502, f"Could not resolve city coordinates: {exc}") from exc
    try:
        return upsert_city(payload)
    except Exception as exc:
        raise HTTPException(502, f"Could not save city: {exc}") from exc
