"""Database adapter: Supabase when configured, SQLite for local development."""
from __future__ import annotations

import sqlite3
from typing import Any

from supabase import Client, create_client

from config import settings

_client: Client | None = None


def _sqlite() -> sqlite3.Connection:
    conn = sqlite3.connect(settings.sqlite_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript("""
      CREATE TABLE IF NOT EXISTS cities (
        id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL UNIQUE, state TEXT,
        country TEXT DEFAULT 'India', latitude REAL, longitude REAL, population INTEGER
      );
      CREATE TABLE IF NOT EXISTS thermal_readings (
        id INTEGER PRIMARY KEY AUTOINCREMENT, city_id INTEGER, city_name TEXT NOT NULL,
        recorded_at TEXT NOT NULL, temperature_c REAL NOT NULL, feels_like_c REAL,
        humidity_percent REAL, weather_code INTEGER, wind_speed_kmh REAL,
        uhi_delta_c REAL, uhi_intensity TEXT,
        FOREIGN KEY(city_id) REFERENCES cities(id)
      );
    """)
    conn.commit()
    return conn


def init_db() -> None:
    global _client
    if settings.supabase_url and settings.supabase_key:
        _client = create_client(settings.supabase_url, settings.supabase_key)
    else:
        conn = _sqlite()
        conn.close()


def db_kind() -> str:
    return "supabase" if _client else "sqlite"


def check_db() -> tuple[bool, str | None]:
    try:
        if _client:
            _client.table("cities").select("id").limit(1).execute()
        else:
            conn = _sqlite()
            conn.execute("SELECT 1").fetchone()
            conn.close()
        return True, None
    except Exception as exc:
        return False, str(exc)


def list_cities(search: str | None = None, state: str | None = None) -> list[dict[str, Any]]:
    if _client:
        q = _client.table("cities").select("*")
        if search: q = q.ilike("name", f"%{search}%")
        if state: q = q.ilike("state", state)
        return q.order("name").execute().data or []
    conn = _sqlite()
    sql, args = "SELECT * FROM cities WHERE 1=1", []
    if search: sql += " AND name LIKE ?"; args.append(f"%{search}%")
    if state: sql += " AND state LIKE ?"; args.append(state)
    rows = [dict(r) for r in conn.execute(sql + " ORDER BY name", args).fetchall()]
    conn.close()
    return rows


def upsert_city(data: dict[str, Any]) -> dict[str, Any]:
    payload = {k: v for k, v in data.items() if v is not None}
    if _client:
        # Existing public.cities deployments may add fields; keep this payload to core columns.
        return _client.table("cities").upsert(payload, on_conflict="name").execute().data[0]
    conn = _sqlite()
    conn.execute("""INSERT INTO cities(name,state,country,latitude,longitude,population)
      VALUES(:name,:state,:country,:latitude,:longitude,:population)
      ON CONFLICT(name) DO UPDATE SET state=excluded.state,country=excluded.country,
      latitude=COALESCE(excluded.latitude,cities.latitude),longitude=COALESCE(excluded.longitude,cities.longitude),
      population=COALESCE(excluded.population,cities.population)""", {"state": None, "country": "India", "latitude": None, "longitude": None, "population": None, **payload})
    conn.commit()
    row = dict(conn.execute("SELECT * FROM cities WHERE name=?", (payload["name"],)).fetchone())
    conn.close()
    return row


def get_city(city_id: str | int | None = None, city_name: str | None = None) -> dict[str, Any] | None:
    if _client:
        q = _client.table("cities").select("*")
        q = q.eq("id", city_id) if city_id is not None else q.ilike("name", city_name or "")
        rows = q.limit(1).execute().data or []
        return rows[0] if rows else None
    conn = _sqlite()
    if city_id is not None: row = conn.execute("SELECT * FROM cities WHERE id=?", (city_id,)).fetchone()
    else: row = conn.execute("SELECT * FROM cities WHERE name=? COLLATE NOCASE", (city_name,)).fetchone()
    conn.close()
    return dict(row) if row else None


def save_reading(data: dict[str, Any]) -> dict[str, Any]:
    payload = {k: v for k, v in data.items() if v is not None}
    if _client:
        # Add optional meteorological columns to thermal_readings if your schema lacks them.
        return _client.table("thermal_readings").insert(payload).execute().data[0]
    conn = _sqlite()
    fields = ["city_id", "city_name", "recorded_at", "temperature_c", "feels_like_c", "humidity_percent", "weather_code", "wind_speed_kmh", "uhi_delta_c", "uhi_intensity"]
    values = [payload.get(k) for k in fields]
    cur = conn.execute(f"INSERT INTO thermal_readings ({','.join(fields)}) VALUES ({','.join('?' for _ in fields)})", values)
    conn.commit()
    row = dict(conn.execute("SELECT * FROM thermal_readings WHERE id=?", (cur.lastrowid,)).fetchone())
    conn.close()
    return row


def list_readings(city_id: str | int | None = None, city_name: str | None = None, limit: int = 100) -> list[dict[str, Any]]:
    if _client:
        q = _client.table("thermal_readings").select("*")
        if city_id is not None: q = q.eq("city_id", city_id)
        if city_name: q = q.ilike("city_name", city_name)
        return q.order("recorded_at", desc=True).limit(limit).execute().data or []
    conn = _sqlite()
    sql, args = "SELECT * FROM thermal_readings WHERE 1=1", []
    if city_id is not None: sql += " AND city_id=?"; args.append(city_id)
    if city_name: sql += " AND city_name=? COLLATE NOCASE"; args.append(city_name)
    rows = [dict(r) for r in conn.execute(sql + " ORDER BY recorded_at DESC LIMIT ?", (*args, limit)).fetchall()]
    conn.close()
    return rows
