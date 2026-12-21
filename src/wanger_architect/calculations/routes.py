"""Authenticated API adapter for deterministic calculations."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends

from pydantic import BaseModel, ConfigDict, Field

from wanger_architect.calculations import calculate
from wanger_architect.core.errors import ApplicationError
from wanger_architect.core.redis import consume_rate_limit
from wanger_architect.users.dependencies import current_user
from wanger_architect.users.models import User

router = APIRouter(prefix="/calculations", tags=["calculations"])


class CalculationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    inputs: dict[str, Any] = Field(min_length=1, max_length=40)


@router.post("/{tool}")
async def run_calculation(
    tool: str,
    payload: CalculationRequest,
    user: Annotated[User, Depends(current_user)],
) -> dict[str, Any]:
    try:
        allowed = await consume_rate_limit(f"calculations:{user.id}", 30, 60)
    except Exception as exc:
        raise ApplicationError(
            "calculation_temporarily_unavailable",
            "Calculation service is temporarily unavailable",
            503,
        ) from exc
    if not allowed:
        raise ApplicationError(
            "calculation_rate_limit_exceeded",
            "Too many calculation requests. Try again later.",
            429,
        )
    try:
        return calculate(tool, payload.inputs)
    except ValueError as exc:
        message = str(exc)
        if message.startswith("Unsupported calculation"):
            raise ApplicationError("unsupported_calculation", message, 404) from exc
        raise ApplicationError("invalid_calculation_input", message, 422) from exc
