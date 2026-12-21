from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

from wanger_architect.core.database import check_database
from wanger_architect.core.redis import check_redis

router = APIRouter()


class HealthResponse(BaseModel):
    status: str
    service: str


@router.get("/health", response_model=HealthResponse, tags=["operations"])
async def health() -> HealthResponse:
    return HealthResponse(status="ok", service="wanger-architect")


@router.get("/ready", tags=["operations"])
async def readiness() -> dict[str, str]:
    try:
        await check_database()
        await check_redis()
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"code": "dependencies_unavailable", "message": "Service is not ready"},
        ) from exc
    return {"status": "ready"}
