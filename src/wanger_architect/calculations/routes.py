"""Authenticated API for deterministic calculations and private history."""

from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from wanger_architect.calculations import calculate
from wanger_architect.calculations.engine import ENGINE_VERSION
from wanger_architect.calculations.models import CalculationRecord
from wanger_architect.core.database import get_session
from wanger_architect.core.errors import ApplicationError
from wanger_architect.core.redis import consume_rate_limit
from wanger_architect.projects.models import Project
from wanger_architect.users.dependencies import current_user
from wanger_architect.users.models import AuditEvent, User

router = APIRouter(prefix="/calculations", tags=["calculations"])


class CalculationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    inputs: dict[str, Any] = Field(min_length=1, max_length=40)


class CalculationSaveRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tool: str = Field(min_length=1, max_length=80)
    inputs: dict[str, Any] = Field(min_length=1, max_length=40)
    title: str | None = Field(default=None, max_length=160)
    project_id: UUID | None = None


async def _check_rate_limit(user: User) -> None:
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


def _run(tool: str, inputs: dict[str, Any]) -> dict[str, Any]:
    try:
        return calculate(tool, inputs)
    except ValueError as exc:
        message = str(exc)
        if message.startswith("Unsupported calculation"):
            raise ApplicationError("unsupported_calculation", message, 404) from exc
        raise ApplicationError("invalid_calculation_input", message, 422) from exc


def _record_payload(record: CalculationRecord, *, include_details: bool) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "id": str(record.id),
        "tool": record.tool,
        "title": record.title,
        "engine_version": record.engine_version,
        "project_id": str(record.project_id) if record.project_id else None,
        "created_at": record.created_at,
    }
    if include_details:
        payload["inputs"] = record.inputs_json
        payload["result"] = record.result_json
    return payload


@router.post("/history", status_code=201)
async def save_calculation(
    payload: CalculationSaveRequest,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> dict[str, Any]:
    await _check_rate_limit(user)
    result = _run(payload.tool, payload.inputs)
    project: Project | None = None
    if payload.project_id is not None:
        project = await session.scalar(
            select(Project).where(
                Project.id == payload.project_id,
                Project.owner_id == user.id,
                Project.archived_at.is_(None),
            )
        )
        if project is None:
            raise ApplicationError("project_not_found", "Project not found", 404)
    title = payload.title.strip() if payload.title is not None else ""
    if not title:
        title = payload.tool.replace(".", " ").replace("_", " ").title()
    record = CalculationRecord(
        owner_id=user.id,
        project_id=project.id if project else None,
        tool=payload.tool,
        title=title,
        engine_version=ENGINE_VERSION,
        inputs_json=result["inputs"],
        result_json=result,
    )
    session.add(record)
    await session.flush()
    session.add(
        AuditEvent(
            actor_user_id=user.id,
            target_user_id=user.id,
            event_type="calculation.saved",
            metadata_json={
                "calculation_id": str(record.id),
                "tool": record.tool,
                "project_id": str(record.project_id) if record.project_id else None,
            },
        )
    )
    await session.commit()
    await session.refresh(record)
    return _record_payload(record, include_details=True)


@router.get("/history")
async def list_calculation_history(
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
    limit: Annotated[int, Query(ge=1, le=50)] = 20,
    offset: Annotated[int, Query(ge=0, le=10_000)] = 0,
    project_id: UUID | None = None,
) -> dict[str, Any]:
    query = select(CalculationRecord).where(CalculationRecord.owner_id == user.id)
    if project_id is not None:
        query = query.where(CalculationRecord.project_id == project_id)
    rows = await session.scalars(
        query.order_by(desc(CalculationRecord.created_at), desc(CalculationRecord.id))
        .limit(limit)
        .offset(offset)
    )
    return {
        "items": [_record_payload(row, include_details=False) for row in rows],
        "limit": limit,
        "offset": offset,
    }


@router.get("/history/{calculation_id}")
async def get_calculation_history_item(
    calculation_id: UUID,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> dict[str, Any]:
    record = await session.scalar(
        select(CalculationRecord).where(
            CalculationRecord.id == calculation_id,
            CalculationRecord.owner_id == user.id,
        )
    )
    if record is None:
        raise ApplicationError("calculation_not_found", "Calculation not found", 404)
    return _record_payload(record, include_details=True)


@router.delete("/history/{calculation_id}", status_code=204)
async def delete_calculation_history_item(
    calculation_id: UUID,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> Response:
    record = await session.scalar(
        select(CalculationRecord).where(
            CalculationRecord.id == calculation_id,
            CalculationRecord.owner_id == user.id,
        )
    )
    if record is None:
        raise ApplicationError("calculation_not_found", "Calculation not found", 404)
    session.add(
        AuditEvent(
            actor_user_id=user.id,
            target_user_id=user.id,
            event_type="calculation.deleted",
            metadata_json={"calculation_id": str(record.id), "tool": record.tool},
        )
    )
    await session.delete(record)
    await session.commit()
    return Response(status_code=204)


@router.post("/{tool}")
async def run_calculation(
    tool: str,
    payload: CalculationRequest,
    user: Annotated[User, Depends(current_user)],
) -> dict[str, Any]:
    await _check_rate_limit(user)
    return _run(tool, payload.inputs)


