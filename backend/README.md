# ThermalLabs API

FastAPI service for the ThermalLabs React + TypeScript + Leaflet client. It uses the existing Supabase `public.cities` and `public.thermal_readings` tables when configured, and otherwise creates a local SQLite database for development.

## Setup

Use Python 3.11 or newer. From this directory:

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env  # PowerShell; use cp on macOS/Linux
```

Set `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` in `.env` to use Supabase. Keep the service role key on the server; never put it in the frontend. Leave both unset to use SQLite. `ALLOWED_ORIGINS` is a comma-separated list and defaults to localhost ports 5173 and 3000.

## Run

```bash
uvicorn main:app --reload
```

Open [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs). The interactive API supports trying requests directly.

## Endpoints

- `GET /health` — API and database status.
- `GET /api/cities?search=Delhi&state=Delhi` — list/filter tracked cities.
- `POST /api/cities` — add or update a city; coordinates are geocoded when omitted.
- `GET /api/readings?city_id=1&limit=100` — newest readings, optionally filtered by city ID/name.
- `POST /api/readings/ingest` — body `{"city_name":"Delhi"}`, `{"city_id":1}`, or `{"all_cities":true}`. Fetches Open-Meteo data, computes a rolling hourly temperature anomaly, and stores records.
- `GET /api/analytics/uhi-summary` — summary and five hottest cities from each tracked city's latest reading.

Examples:

```bash
curl http://127.0.0.1:8000/health
curl -X POST http://127.0.0.1:8000/api/cities -H "Content-Type: application/json" -d '{"name":"Delhi","state":"Delhi"}'
curl -X POST http://127.0.0.1:8000/api/readings/ingest -H "Content-Type: application/json" -d '{"city_name":"Delhi"}'
```

## Supabase schema notes

The adapter expects city fields `id`, `name`, `state`, `country`, `latitude`, `longitude`, and `population`; `name` should have a unique constraint for upsert. Reading writes use `city_id`, `city_name`, `recorded_at`, `temperature_c`, `feels_like_c`, `humidity_percent`, `weather_code`, `wind_speed_kmh`, `uhi_delta_c`, and `uhi_intensity`. Add optional columns to `public.thermal_readings` if the current table only contains a subset. Supabase operations are isolated in `db.py` so deployed schema differences can be accommodated there.

## Frontend connection

Set the React app's API base URL to `http://127.0.0.1:8000`; render `/api/cities` as Leaflet markers from latitude/longitude and use `/api/readings` or `/api/analytics/uhi-summary` for popups and charts. Send ingest requests to refresh data, then reload the relevant readings.
