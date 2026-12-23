from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from wanger_architect.core.database import get_session
from wanger_architect.core.errors import ApplicationError
from wanger_architect.projects.models import Project, ProjectNote, ProjectTask
from wanger_architect.projects.schemas import (
    NoteCreate,
    NoteOut,
    ProjectCreate,
    ProjectListOut,
    ProjectOut,
    ProjectUpdate,
    TaskCreate,
    TaskOut,
    TaskUpdate,
)
from wanger_architect.users.dependencies import current_user
from wanger_architect.users.models import AuditEvent, User

router = APIRouter(prefix="/projects", tags=["projects"])


async def _owned_project(
    session: AsyncSession, user: User, project_id: UUID, *, lock: bool = False
) -> Project:
    query = select(Project).where(Project.id == project_id, Project.owner_id == user.id)
    if lock:
        query = query.with_for_update()
    project = await session.scalar(query)
    if project is None:
        raise ApplicationError("project_not_found", "Project not found", 404)
    return project


def _audit(user: User, event: str, project: Project) -> AuditEvent:
    return AuditEvent(
        actor_user_id=user.id, target_user_id=user.id, event_type=event,
        metadata_json={"project_id": str(project.id)},
    )


def _active(project: Project) -> None:
    if project.archived_at is not None:
        raise ApplicationError("project_archived", "Restore the project before editing it", 409)


@router.get("", response_model=ProjectListOut)
async def list_projects(
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
    include_archived: bool = False,
    limit: Annotated[int, Query(ge=1, le=50)] = 20,
    offset: Annotated[int, Query(ge=0, le=10_000)] = 0,
) -> ProjectListOut:
    query = select(Project).where(Project.owner_id == user.id)
    if not include_archived:
        query = query.where(Project.archived_at.is_(None))
    rows = await session.scalars(
        query.order_by(desc(Project.updated_at), desc(Project.id)).limit(limit).offset(offset)
    )
    return ProjectListOut(
        items=[ProjectOut.model_validate(x) for x in rows],
        limit=limit,
        offset=offset,
    )


@router.post("", response_model=ProjectOut, status_code=201)
async def create_project(
    payload: ProjectCreate,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> ProjectOut:
    project = Project(owner_id=user.id, **payload.model_dump())
    session.add(project)
    await session.flush()
    session.add(_audit(user, "project.created", project))
    await session.commit()
    await session.refresh(project)
    return ProjectOut.model_validate(project)


@router.get("/{project_id}", response_model=ProjectOut)
async def get_project(
    project_id: UUID, user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> ProjectOut:
    return ProjectOut.model_validate(await _owned_project(session, user, project_id))


@router.patch("/{project_id}", response_model=ProjectOut)
async def update_project(
    project_id: UUID, payload: ProjectUpdate,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> ProjectOut:
    project = await _owned_project(session, user, project_id, lock=True)
    _active(project)
    changes = payload.model_dump(exclude_unset=True)
    if changes.get("name", "valid") is None or changes.get("status", "valid") is None:
        raise ApplicationError(
            "invalid_project_field", "Project name and status cannot be empty", 422
        )
    for key, value in changes.items():
        setattr(project, key, value)
    project.updated_at = datetime.now(UTC)
    session.add(_audit(user, "project.updated", project))
    await session.commit()
    await session.refresh(project)
    return ProjectOut.model_validate(project)


@router.post("/{project_id}/archive", response_model=ProjectOut)
async def archive_project(
    project_id: UUID, user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> ProjectOut:
    project = await _owned_project(session, user, project_id, lock=True)
    if project.archived_at is None:
        project.archived_at = datetime.now(UTC)
        project.status = "archived"
        project.updated_at = project.archived_at
        session.add(_audit(user, "project.archived", project))
        await session.commit()
        await session.refresh(project)
    return ProjectOut.model_validate(project)


@router.post("/{project_id}/restore", response_model=ProjectOut)
async def restore_project(
    project_id: UUID, user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> ProjectOut:
    project = await _owned_project(session, user, project_id, lock=True)
    if project.archived_at is not None:
        project.archived_at = None
        project.status = "active"
        project.updated_at = datetime.now(UTC)
        session.add(_audit(user, "project.restored", project))
        await session.commit()
        await session.refresh(project)
    return ProjectOut.model_validate(project)


@router.get("/{project_id}/notes", response_model=list[NoteOut])
async def list_notes(
    project_id: UUID, user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> list[NoteOut]:
    await _owned_project(session, user, project_id)
    rows = await session.scalars(
        select(ProjectNote).where(
            ProjectNote.project_id == project_id, ProjectNote.owner_id == user.id
        ).order_by(desc(ProjectNote.created_at), desc(ProjectNote.id)).limit(limit)
    )
    return [NoteOut.model_validate(x) for x in rows]


@router.post("/{project_id}/notes", response_model=NoteOut, status_code=201)
async def create_note(
    project_id: UUID, payload: NoteCreate,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> NoteOut:
    project = await _owned_project(session, user, project_id)
    _active(project)
    note = ProjectNote(project_id=project.id, owner_id=user.id, **payload.model_dump())
    session.add(note)
    session.add(_audit(user, "project.note_created", project))
    project.updated_at = datetime.now(UTC)
    await session.commit()
    await session.refresh(note)
    return NoteOut.model_validate(note)


@router.delete("/{project_id}/notes/{note_id}", status_code=204)
async def delete_note(
    project_id: UUID, note_id: UUID, user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> Response:
    project = await _owned_project(session, user, project_id)
    note = await session.scalar(select(ProjectNote).where(
        ProjectNote.id == note_id, ProjectNote.project_id == project.id,
        ProjectNote.owner_id == user.id,
    ))
    if note is None:
        raise ApplicationError("project_note_not_found", "Project note not found", 404)
    await session.delete(note)
    session.add(_audit(user, "project.note_deleted", project))
    project.updated_at = datetime.now(UTC)
    await session.commit()
    return Response(status_code=204)


@router.get("/{project_id}/tasks", response_model=list[TaskOut])
async def list_tasks(
    project_id: UUID, user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
    status: str | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> list[TaskOut]:
    await _owned_project(session, user, project_id)
    query = select(ProjectTask).where(
        ProjectTask.project_id == project_id, ProjectTask.owner_id == user.id
    )
    if status is not None:
        if status not in {"todo", "in_progress", "done"}:
            raise ApplicationError("invalid_task_status", "Unsupported task status", 422)
        query = query.where(ProjectTask.status == status)
    rows = await session.scalars(
        query.order_by(
            ProjectTask.due_at.asc().nulls_last(), desc(ProjectTask.created_at)
        ).limit(limit)
    )
    return [TaskOut.model_validate(x) for x in rows]


@router.post("/{project_id}/tasks", response_model=TaskOut, status_code=201)
async def create_task(
    project_id: UUID, payload: TaskCreate,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> TaskOut:
    project = await _owned_project(session, user, project_id)
    _active(project)
    task = ProjectTask(project_id=project.id, owner_id=user.id, **payload.model_dump())
    session.add(task)
    session.add(_audit(user, "project.task_created", project))
    project.updated_at = datetime.now(UTC)
    await session.commit()
    await session.refresh(task)
    return TaskOut.model_validate(task)


@router.patch("/{project_id}/tasks/{task_id}", response_model=TaskOut)
async def update_task(
    project_id: UUID, task_id: UUID, payload: TaskUpdate,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> TaskOut:
    project = await _owned_project(session, user, project_id, lock=True)
    _active(project)
    task = await session.scalar(select(ProjectTask).where(
        ProjectTask.id == task_id, ProjectTask.project_id == project.id,
        ProjectTask.owner_id == user.id,
    ).with_for_update())
    if task is None:
        raise ApplicationError("project_task_not_found", "Project task not found", 404)
    changes = payload.model_dump(exclude_unset=True)
    if any(changes.get(key, "valid") is None for key in ("title", "status", "priority")):
        raise ApplicationError("invalid_task_field", "Required task fields cannot be empty", 422)
    for key, value in changes.items():
        setattr(task, key, value)
    task.updated_at = datetime.now(UTC)
    project.updated_at = task.updated_at
    session.add(_audit(user, "project.task_updated", project))
    await session.commit()
    await session.refresh(task)
    return TaskOut.model_validate(task)


@router.delete("/{project_id}/tasks/{task_id}", status_code=204)
async def delete_task(
    project_id: UUID, task_id: UUID, user: Annotated[User, Depends(current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> Response:
    project = await _owned_project(session, user, project_id)
    task = await session.scalar(select(ProjectTask).where(
        ProjectTask.id == task_id, ProjectTask.project_id == project.id,
        ProjectTask.owner_id == user.id,
    ))
    if task is None:
        raise ApplicationError("project_task_not_found", "Project task not found", 404)
    await session.delete(task)
    session.add(_audit(user, "project.task_deleted", project))
    project.updated_at = datetime.now(UTC)
    await session.commit()
    return Response(status_code=204)
