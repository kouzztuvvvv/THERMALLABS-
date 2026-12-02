from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from db import init_db
from routes import cities, health, readings


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="ThermalLabs API", description="Urban Heat Island analytics for Indian cities", version="1.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=settings.allowed_origins, allow_credentials=True,
                   allow_methods=["*"], allow_headers=["*"])
app.include_router(health.router)
app.include_router(cities.router)
app.include_router(readings.router)


@app.get("/")
def root() -> dict[str, str]:
    return {"service": "ThermalLabs API", "docs": "/docs", "health": "/health"}
