from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from wanger_architect.core.database import get_session
from wanger_architect.core.errors import ApplicationError
from wanger_architect.users.dependencies import current_user
from wanger_architect.users.models import AuditEvent, User

router = APIRouter(prefix="/admin", tags=["administration"])


class AuditEventSummary(BaseModel):
    id: UUID
    actor_user_id: UUID | None
    target_user_id: UUID | None
    event_type: str
    created_at: datetime


def require_admin(user: User) -> None:
    if user.status != "active" or user.role != "admin":
        raise ApplicationError("admin_required", "Administrator access is required", 403)


@router.get("/audit-events", response_model=list[AuditEventSummary])
async def list_audit_events(
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0, le=10000)] = 0,
) -> list[AuditEventSummary]:
    require_admin(user)
    events = await session.scalars(
        select(AuditEvent)
        .order_by(desc(AuditEvent.created_at), desc(AuditEvent.id))
        .limit(limit)
        .offset(offset)
    )
    # Deliberately omit metadata_json: audit payloads must not become a PII export API.
    return [
        AuditEventSummary(
            id=event.id,
            actor_user_id=event.actor_user_id,
            target_user_id=event.target_user_id,
            event_type=event.event_type,
            created_at=event.created_at,
        )
        for event in events
    ]
