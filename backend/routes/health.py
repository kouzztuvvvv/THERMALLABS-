from datetime import datetime, timezone

from fastapi import APIRouter

from db import check_db, db_kind
from models import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    ok, detail = check_db()
    return HealthResponse(status="ok" if ok else "degraded", database="connected" if ok else "unavailable",
                          timestamp=datetime.now(timezone.utc), detail=detail if not ok else db_kind())
