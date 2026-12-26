from fastapi import APIRouter
from pydantic import BaseModel

from app.core.config import get_settings
from app.database.session import check_database_connection

router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    status: str
    database: str
    maps_provider: str


@router.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    settings = get_settings()
    db_ok = check_database_connection()
    return HealthResponse(
        status="ok" if db_ok else "degraded",
        database="connected" if db_ok else "unavailable",
        maps_provider=settings.maps_provider,
    )
