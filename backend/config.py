"""Application configuration loaded from environment and optional .env file."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env")


def _origins() -> list[str]:
    raw = os.getenv("ALLOWED_ORIGINS", "http://localhost:5173,http://localhost:3000")
    return [origin.strip() for origin in raw.split(",") if origin.strip()]


@dataclass(frozen=True)
class Settings:
    supabase_url: str | None = os.getenv("SUPABASE_URL")
    supabase_key: str | None = os.getenv("SUPABASE_SERVICE_ROLE_KEY") or os.getenv("SUPABASE_ANON_KEY")
    allowed_origins: list[str] = None  # type: ignore[assignment]
    sqlite_path: str = os.getenv("SQLITE_PATH", str(Path(__file__).resolve().parent / "thermallabs.db"))
    open_meteo_timeout: float = float(os.getenv("OPEN_METEO_TIMEOUT", "20"))

    def __post_init__(self) -> None:
        object.__setattr__(self, "allowed_origins", _origins())


settings = Settings()
