from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class City(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str | int | None = None
    name: str
    state: str | None = None
    country: str = "India"
    latitude: float | None = None
    longitude: float | None = None
    population: int | None = None


class ThermalReading(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="allow")
    id: str | int | None = None
    city_id: str | int | None = None
    city_name: str | None = None
    recorded_at: datetime
    temperature_c: float
    feels_like_c: float | None = None
    humidity_percent: float | None = None
    weather_code: int | None = None
    wind_speed_kmh: float | None = None
    uhi_delta_c: float | None = None
    uhi_intensity: str | None = None


class IngestRequest(BaseModel):
    city_id: str | int | None = None
    city_name: str | None = None
    all_cities: bool = False


class HealthResponse(BaseModel):
    status: str
    database: str
    timestamp: datetime
    detail: str | None = None


class UhiSummary(BaseModel):
    count: int
    max_temperature_c: float | None
    mean_temperature_c: float | None
    min_temperature_c: float | None
    mean_uhi_delta_c: float | None
    hottest_cities: list[dict[str, Any]]
