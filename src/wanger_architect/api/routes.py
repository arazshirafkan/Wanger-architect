from datetime import UTC, datetime
from typing import Literal

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, ConfigDict

from wanger_architect.core.redis import record_public_event

router = APIRouter()


class HealthResponse(BaseModel):
    status: str
    service: str


class PublicEventRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    event: Literal[
        "landing_view",
        "workspace_open",
        "calculators_open",
        "projects_open",
        "documents_open",
        "help_open",
    ]


@router.get("/health", response_model=HealthResponse, tags=["operations"])
async def health() -> HealthResponse:
    return HealthResponse(status="ok", service="wanger-architect")


@router.get("/ready", tags=["operations"])
async def readiness() -> dict[str, str]:
    from fastapi import HTTPException, status

    from wanger_architect.core.database import check_database
    from wanger_architect.core.redis import check_redis

    try:
        await check_database()
        await check_redis()
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"code": "dependencies_unavailable", "message": "Service is not ready"},
        ) from exc
    return {"status": "ready"}


@router.post(
    "/telemetry/events",
    status_code=status.HTTP_202_ACCEPTED,
    tags=["privacy"],
)
async def record_telemetry(payload: PublicEventRequest) -> dict[str, bool]:
    day = datetime.now(UTC).date().isoformat()
    try:
        await record_public_event(payload.event, day)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"code": "analytics_unavailable", "message": "Analytics is temporarily unavailable"},
        ) from exc
    return {"accepted": True}
